package lab.ircv.ventuno.fpv;

import android.net.ConnectivityManager;
import android.net.LinkAddress;
import android.net.LinkProperties;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.SystemClock;

import java.io.IOException;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;

final class VehicleDiscovery {
    private static final int PORT = 8743;
    private static final byte[] REQUEST = "VENTUNO-FPV?".getBytes(StandardCharsets.US_ASCII);
    private static final byte[] RESPONSE = "VENTUNO-FPV!".getBytes(StandardCharsets.US_ASCII);
    private volatile boolean cancelled;

    void cancel() { cancelled = true; }

    static WifiSetup parse(byte[] reply, int length, byte[] query, String host) {
        if (length != 76) return null;
        for (int i = 0; i < 28; i++) {
            if (reply[i] != (i < 12 ? RESPONSE[i] : query[i])) return null;
        }
        String key = Base64.getUrlEncoder().withoutPadding().encodeToString(Arrays.copyOfRange(reply, 28, 76));
        return new WifiSetup(host, key);
    }

    private static Network wlan(ConnectivityManager manager) {
        for (Network net : manager.getAllNetworks()) {
            NetworkCapabilities caps = manager.getNetworkCapabilities(net);
            if (caps != null && caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) return net;
        }
        return null;
    }

    Map<String, WifiSetup> search(ConnectivityManager manager, String lastHost, boolean waitForWifi) {
        Map<String, WifiSetup> found = new LinkedHashMap<>();
        long end = SystemClock.elapsedRealtime() + (waitForWifi ? 8000 : 1200);
        Network net;
        while ((net = wlan(manager)) == null && !cancelled && SystemClock.elapsedRealtime() < end)
            SystemClock.sleep(150);
        if (net == null || cancelled) return found;
        LinkProperties props = manager.getLinkProperties(net);
        if (props == null) return found;
        for (LinkAddress local : props.getLinkAddresses()) {
            if (!(local.getAddress() instanceof Inet4Address) || local.getPrefixLength() < 1 ||
                    local.getPrefixLength() > 30) continue;
            byte[] broadcast = local.getAddress().getAddress();
            for (int bit = local.getPrefixLength(); bit < 32; bit++)
                broadcast[bit / 8] |= (byte) (128 >> (bit % 8));
            byte[] request = new byte[28];
            new SecureRandom().nextBytes(request);
            System.arraycopy(REQUEST, 0, request, 0, REQUEST.length);
            try (DatagramSocket socket = new DatagramSocket()) {
                net.bindSocket(socket);
                socket.setBroadcast(true);
                socket.setSoTimeout(110);
                InetAddress target = InetAddress.getByAddress(broadcast);
                InetAddress previous = null;
                if (lastHost.matches("[0-9]{1,3}([.][0-9]{1,3}){3}")) {
                    InetAddress candidate = InetAddress.getByName(lastHost);
                    if (local.getAddress() instanceof Inet4Address && candidate instanceof Inet4Address &&
                            sameLan(candidate.getAddress(), broadcast, local.getPrefixLength())) previous = candidate;
                }
                byte[] buffer = new byte[96];
                for (int attempt = 0; attempt < 3 && !cancelled; attempt++) {
                    if (previous != null) socket.send(new DatagramPacket(request, 28, previous, PORT));
                    socket.send(new DatagramPacket(request, 28, target, PORT));
                    long until = SystemClock.elapsedRealtime() + 400;
                    while (!cancelled && SystemClock.elapsedRealtime() < until && found.size() < 16) {
                        DatagramPacket packet = new DatagramPacket(buffer, buffer.length);
                        try { socket.receive(packet); } catch (SocketTimeoutException timeout) { continue; }
                        if (packet.getPort() != PORT || !(packet.getAddress() instanceof Inet4Address)
                                || !sameLan(packet.getAddress().getAddress(), broadcast, local.getPrefixLength())) continue;
                        WifiSetup setup = parse(buffer, packet.getLength(), request, packet.getAddress().getHostAddress());
                        if (setup != null) {
                            setup.network = net;
                            found.put(setup.host, setup);
                        }
                    }
                    if (!found.isEmpty()) break;
                }
            } catch (IOException ignored) {
                // Networks can change while the Wi-Fi panel closes.
            }
            break;
        }
        return found;
    }

    private static boolean sameLan(byte[] ip, byte[] broadcast, int prefix) {
        for (int i = 0; i < prefix; i++)
            if (((ip[i / 8] ^ broadcast[i / 8]) & (128 >> (i % 8))) != 0) return false;
        return true;
    }
}
