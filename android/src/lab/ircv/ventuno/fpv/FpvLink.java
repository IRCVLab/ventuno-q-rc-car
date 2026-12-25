package lab.ircv.ventuno.fpv;

import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothSocket;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.SystemClock;
import android.util.Base64;

import java.io.Closeable;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.Arrays;
import java.util.UUID;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

final class FpvLink {
    static final UUID SERVICE = UUID.fromString("776835bf-3e2f-45de-bc9b-c84590027f8f");
    static final String[] PRESETS = {"빠르게 · 160×90 / 10 fps", "균형 · 256×144 / 8 fps",
            "선명하게 · 320×180 / 5 fps"};
    static final String[] WIFI_PRESETS = {"빠르게 · 480×270 / 15 fps", "균형 · 640×360 / 15 fps",
            "선명하게 · 960×540 / 15 fps"};
    private static final int[] BT_FRAME_INTERVAL = {100, 125, 200};
    private static final int WIFI_PORT = 8742;

    private final long startedAt = SystemClock.elapsedRealtime();
    private final BluetoothDevice device;
    private final String host;
    private android.net.Network network;
    private final byte[] wifiKey;
    private Closeable socket;
    private volatile boolean closed;
    private volatile int demand;
    volatile boolean alignmentAvailable;
    volatile String alignmentReport="";
    private volatile boolean alignScreen, alignOpen, foreground;
    private volatile int alignAction;
    synchronized void alignmentScreen(boolean active) {
        alignScreen=true;
        input(0,0);
        foreground=active;
        if (!active) alignAction=2<<8;
    }
    synchronized boolean requestAlignment(int op, int argument) {
        if (closed || !controllerReady || !alignOpen || !alignmentAvailable || !foreground ||
                (op!=2 && (alignAction!=0 || alignmentReport.isEmpty()))) return false;
        alignAction=(op<<8)|(argument&255);
        return true;
    }
    private synchronized int alignmentCommand(long now) {
        int action=alignAction;
        alignAction=0;
        if (!alignOpen) {alignOpen=true;return 0;}
        if (!foreground || now-inputAt>160 || frame==null || now-frame.time>1000 ||
                now-lastAckAt>220) return 2<<8;
        return action;
    }
    private volatile int agentLimit;
    volatile int agentState;
    volatile String agentVersion = "";
    volatile boolean agentFailed, segAvailable;
    volatile int viewMode;
    volatile String agentError = "";
    private int congested;
    void selectView(int mode) {
        viewMode=segAvailable && mode>=0 && mode<=2 ? mode : 0;
    }
    volatile boolean neutralPending;
    private volatile boolean neutralSent;
    private volatile boolean sentAgent;
    void agent(int cap) {
        if (cap > 0 && !agentFailed && controllerReady && !closed) {
            demand = 0;
            inputAt = SystemClock.elapsedRealtime();
            agentLimit = Math.min(100, cap);
        } else {
            agentLimit = 0;
        }
    }
    void startAgent(int cap) {
        if (neutralPending) return;
        agentError = "";
        agentFailed = false;
        agent(cap);
    }
    private volatile long inputAt;
    private volatile int selection;
    private volatile long drivePendingAt;
    private volatile int videoPending = -1;
    volatile long lastAckAt;
    volatile int commandRttMs = -1;
    volatile boolean controllerReady;
    volatile boolean resetControls;
    private long rejectedAt;
    volatile String error;
    volatile Frame frame;

    static final class Frame {
        final Bitmap image;
        final int selection;
        final long time = SystemClock.elapsedRealtime();

        Frame(Bitmap image, int selection) {
            this.image = image;
            this.selection = selection;
        }
    }

    FpvLink(BluetoothDevice device, int initialSelection) {
        this.device = device;
        host = null;
        wifiKey = null;
        selection = initialSelection;
    }

    FpvLink(String host, String key, int initialSelection) {
        device = null;
        this.host = host;
        wifiKey = Base64.decode(key, Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING);
        if (wifiKey.length != 48) throw new IllegalArgumentException("Invalid Wi-Fi key");
        selection = initialSelection;
    }

    FpvLink(WifiSetup setup, int initialSelection) {
        this(setup.host, setup.key, initialSelection);
        network = setup.network;
    }

    boolean isWifi() {
        return wifiKey != null;
    }

    BluetoothDevice bluetoothDevice() { return device; }

    boolean matches(WifiSetup setup) {
        if (wifiKey == null) return false;
        byte[] other = Base64.decode(setup.key, Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING);
        return other.length == 48 && MessageDigest.isEqual(
                Arrays.copyOf(wifiKey, 32), Arrays.copyOf(other, 32));
    }

    void start() {
        new Thread(this::connectAndRead, "fpv-reader").start();
    }

    void input(int throttle, int steering) {
        demand = (throttle & 255) << 8 | steering & 255;
        inputAt = SystemClock.elapsedRealtime();
    }

    void releaseControls() {
        demand = 0;
        inputAt = 0;
        resetControls = false;
    }

    void select(int next) {
        selection = next;
    }

    void checkConnectTimeout() {
        if (lastAckAt == 0 && SystemClock.elapsedRealtime() - startedAt > 12000) {
            fail("차량 응답 없음");
        }
    }

    boolean isClosed() {
        return closed;
    }

    private synchronized void track(Closeable connection) throws IOException {
        if (closed) {
            connection.close();
            throw new IOException("Connection closed");
        }
        socket = connection;
    }

    synchronized void close() {
        if (closed) return;
        closed = true;
        agentLimit = agentState = 0;
        demand = 0;
        Closeable connection = socket;
        socket = null;
        if (connection == null) return;
        // TLS close_notify can write to the network even on a user-initiated stop.
        new Thread(() -> {
            try {
                connection.close();
            } catch (IOException ignored) {
                // The vehicle also has an independent command watchdog.
            }
        }, "fpv-close").start();
    }

    private synchronized void fail(String message) {
        if (!closed) {
            error = message;
            close();
        }
    }

    private void bluetooth() throws IOException {
        BluetoothSocket connection = device.createRfcommSocketToServiceRecord(SERVICE);
        track(connection);
        connection.connect();
        exchange(connection.getInputStream(), connection.getOutputStream());
    }

    private void wifi() throws IOException, GeneralSecurityException {
        byte[] pin = Arrays.copyOfRange(wifiKey, 0, 32);
        X509TrustManager trust = new X509TrustManager() {
            @Override public void checkServerTrusted(X509Certificate[] chain, String authType)
                    throws CertificateException {
                if (chain == null || chain.length == 0) throw new CertificateException("No vehicle certificate");
                chain[0].checkValidity();
                try {
                    byte[] fingerprint = MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded());
                    if (!MessageDigest.isEqual(pin, fingerprint)) throw new CertificateException("Vehicle key mismatch");
                } catch (java.security.NoSuchAlgorithmException exception) {
                    throw new CertificateException(exception);
                }
            }
            @Override public void checkClientTrusted(X509Certificate[] chain, String authType)
                    throws CertificateException {
                throw new CertificateException("Unexpected client certificate");
            }
            @Override public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        };
        SSLContext tls = SSLContext.getInstance("TLS");
        tls.init(null, new TrustManager[]{trust}, null);
        Socket tcp = new Socket();
        track(tcp);
        if (network != null) network.bindSocket(tcp);
        tcp.setTcpNoDelay(true);
        tcp.connect(new InetSocketAddress(host, WIFI_PORT), 3500);
        SSLSocket connection = (SSLSocket) tls.getSocketFactory().createSocket(tcp, host, WIFI_PORT, true);
        track(connection);
        connection.setSoTimeout(3500);
        connection.startHandshake();
        OutputStream output = connection.getOutputStream();
        byte[] auth = new byte[20];
        auth[0] = 'W';
        auth[1] = 'F';
        auth[2] = 'P';
        auth[3] = '1';
        System.arraycopy(wifiKey, 32, auth, 4, 16);
        output.write(auth);
        connection.setSoTimeout(1500);
        exchange(connection.getInputStream(), output);
    }

    private void connectAndRead() {
        String kind = isWifi() ? "Wi-Fi" : "블루투스";
        try {
            if (isWifi()) wifi();
            else bluetooth();
        } catch (IOException | GeneralSecurityException | SecurityException exception) {
            fail(lastAckAt == 0 ? kind + " 연결 실패" : kind + " 연결 끊김");
        } finally {
            close();
        }
    }

    private void exchange(InputStream source, OutputStream output) throws IOException {
        DataInputStream input = new DataInputStream(source);
        new Thread(() -> write(output), "fpv-writer").start();
        byte[] jpeg = new byte[(isWifi() ? 192 : 16) * 1024];
        while (!closed) {
            int kind = input.readUnsignedByte();
            int length = input.readInt();
            if (kind == 'A' && length == 1) {
                int result = input.readUnsignedByte();
                if (result != 0 && result != 1) throw new IOException("Invalid control reply");
                long ackAt = SystemClock.elapsedRealtime();
                if (result == 0) {
                    agentLimit = 0;
                    if (sentAgent) {agentError="제어기 응답 거부"; agentFailed = true;}
                    // A negative reply after the MCU watchdog fired is a live link.
                    // Discard held touches and request neutral before allowing new input.
                    controllerReady = false;
                    demand = 0;
                    resetControls = true;
                    if (rejectedAt == 0) rejectedAt = ackAt;
                    if (ackAt - rejectedAt >= 2000) {
                        fail("중립 확인 실패 · 차량을 확인하세요");
                        return;
                    }
                } else {
                    rejectedAt = 0;
                }
                long sentAt = drivePendingAt;
                if (result == 1 && sentAt != 0) {
                    int sample = (int) (ackAt - sentAt);
                    int average = commandRttMs;
                    congested = sample>110 ? 12 : Math.max(0,congested-1);
                    commandRttMs = average < 0 ? sample : (3 * average + sample + 2) / 4;
                }
                lastAckAt = ackAt;
                controllerReady = result == 1;
                if (result == 1 && neutralSent) {
                    neutralPending = false;
                    if (!agentFailed) agentState = 0;
                }
                drivePendingAt = 0;
            } else if (kind=='C' && alignOpen && length>=2 && length<=1024) {
                byte[] data=new byte[length];
                input.readFully(data);
                alignmentReport=new String(data,java.nio.charset.StandardCharsets.UTF_8);
            } else if (kind == 'I' && length >= 1 && length <= 64 && sentAgent) {
                int state = input.readUnsignedByte();
                byte[] tag = new byte[length-1];
                input.readFully(tag);
                if (state > 4) throw new IOException("Invalid AI state");
                agentVersion = new String(tag, java.nio.charset.StandardCharsets.US_ASCII);
                agentState = state;
                if (state >= 3) {
                    agentError=state==3 ? "보드 AI 서비스 확인" :
                        "LINK".equals(agentVersion) ? "통신 지연 · 제어 간격 초과" :
                        "MCU".equals(agentVersion) ? "제어기 응답 거부" :
                        "STALE".equals(agentVersion) ? "추론 결과 지연" :
                        "INFERENCE".equals(agentVersion) ? "카메라 또는 추론 중단" : "제어 응답 확인";
                    agentLimit = 0;
                    agentFailed = true;
                }
            } else if (kind == 'J'  && length >= 0 && length <= jpeg.length && videoPending >= 0) {
                int requested = videoPending;
                input.readFully(jpeg, 0, length);
                videoPending = -1;
                if (length > 0 && requested == selection) {
                    if (length>=12 && jpeg[2]==(byte)0xff && jpeg[3]==(byte)0xef && jpeg[4]==0 && jpeg[5]==8 &&
                        jpeg[6]=='V' && jpeg[7]=='Q' && jpeg[8]=='S' && jpeg[9]=='E' && jpeg[10]=='G') {
                        segAvailable=true;
                        if (jpeg[11]!=viewMode+1) continue;
                    }
                    int offset=segAvailable ? 12 : 2;
                    if (length>=offset+8 && jpeg[offset]==(byte)255 && jpeg[offset+1]==(byte)239 &&
                        jpeg[offset+2]==0 && jpeg[offset+3]==6 && jpeg[offset+4]=='V' &&
                        jpeg[offset+5]=='Q' && jpeg[offset+6]=='C' && jpeg[offset+7]=='1') alignmentAvailable=true;
                    BitmapFactory.Options options = new BitmapFactory.Options();
                    options.inPreferredConfig = Bitmap.Config.RGB_565;
                    options.inJustDecodeBounds = true;
                    BitmapFactory.decodeByteArray(jpeg, 0, length, options);
                    if (options.outWidth < 1 || options.outWidth > 960 ||
                            options.outHeight < 1 || options.outHeight > 540) continue;
                    options.inJustDecodeBounds = false;
                    Bitmap image = BitmapFactory.decodeByteArray(jpeg, 0, length, options);
                    if (image != null) frame = new Frame(image, requested);
                }
            } else {
                throw new IOException("Unrecognized FPV packet");
            }
        }
    }

    private void write(OutputStream output) {
        long nextDrive = 0;
        long nextVideo = 0;
        byte[] command = new byte[3];
        try {
            while (!closed) {
                long now = SystemClock.elapsedRealtime();
                if (drivePendingAt != 0 && now - drivePendingAt > 650) {
                    fail("차량 응답이 끊겼습니다");
                    return;
                }
                if (now >= nextDrive && drivePendingAt == 0) {
                    int value = controllerReady && !resetControls && now - inputAt < 150 ? demand : 0;
                    int limit = agentLimit;
                    if (limit > 0 && (!controllerReady || resetControls || now - inputAt >= 150 ||
                            now - lastAckAt >= 300 || frame == null || now - frame.time > 1100)) {
                        agentError = !controllerReady || resetControls ? "제어기 연결 확인" :
                            now-inputAt>=150 ? "앱 제어 갱신 지연" : now-lastAckAt>=300 ? "통신 응답 지연" : "미리보기 지연";
                        agentFailed = true;
                        agentLimit = limit = 0;
                        agentState = 4;
                    }
                    sentAgent = limit > 0;
                    command[0] = (byte)(sentAgent ? 'I' : 'D');
                    command[1] = (byte)(sentAgent ? 1 : value >> 8);
                    command[2] = (byte)(sentAgent ? limit : value);
                    neutralSent = !sentAgent && value == 0;
                    if (alignScreen && alignmentAvailable && controllerReady && !sentAgent) {
                        int action=alignmentCommand(now);
                        command[0]='C';command[1]=(byte)(action>>8);command[2]=(byte)action;
                        neutralSent=false;
                    }
                    if (sentAgent) neutralPending = true;
                    drivePendingAt = now;
                    output.write(command);
                    nextDrive = now + 50;
                }
                int wanted = selection;
                if (now >= nextVideo && videoPending < 0 && lastAckAt != 0) {
                    int preset = wanted / 3;
                    command[0] = 'V';
                    command[1] = (byte) preset;
                    int mode=viewMode;
                    command[2] = (byte) (segAvailable && mode>0 ? 2+mode : wanted%3);
                    videoPending = wanted;
                    output.write(command);
                    nextVideo = now + (alignScreen ? (congested>0?230:145) : isWifi() ? (sentAgent || viewMode>0 ? (congested>0 ? 240 : 125) : 66) : BT_FRAME_INTERVAL[preset]);
                }
                Thread.sleep(12);
            }
        } catch (IOException exception) {
            fail(isWifi() ? "Wi-Fi 연결 끊김" : "블루투스 연결 끊김");
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            close();
        }
    }
}
