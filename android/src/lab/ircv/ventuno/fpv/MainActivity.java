package lab.ircv.ventuno.fpv;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothSocket;
import java.io.IOException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.InsetDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public final class MainActivity extends Activity {
    private static final int PANEL = 0xE71B2530;
    private static final int TEXT = 0xFFF0F7FA;
    private static final int MUTED = 0xFFB5C8D3;
    private static final int DRIVE = 0xFF8EE5EA;
    private static final int STOP = 0xFFFFB4AB;
    private static final int LINK_GOOD = 0xFF6DE8A6;
    private static final int LINK_SLOW = 0xFFFFB86A;
    private static final int LINK_LOST = 0xFFFF7679;
    private static final long LINK_WARNING_MS = 120;
    private static final long LINK_STALE_MS = 300;
    private static final int CONNECT_PERMISSION = 11, WIFI_PERMISSION = 12;
    private CarNetwork carNetwork;
    private BluetoothDevice directPermission, directDevice;
    private boolean manualDirect, permissionAnswered, bluetoothPrompt;
    private String directAddress;
    private WifiSetup directSetup, awaitingWifiPermission;
    private Button driveConnect;
    private TextView driveProgress;
    private long nextNetworkCheck;
    private boolean usingSaved;
    private int directRetries;
    private long directRetryAt;
    private static final String[] CAMERAS = {"전방 왼쪽 · CAMERA0", "후방 · CAMERA1", "전방 오른쪽 · CAMERA2"};

    static MainActivity visible;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private SharedPreferences preferences;
    private FpvLink link;
    private BluetoothSocket registering;
    private VehicleDiscovery discovery;
    private boolean returnFromWifi, initialSearch;
    private long reconnectAt, reconnectUntil;
    private FpvLink previousLink;
    private int reconnects;
    private static final int AUTO = 0, WIFI = 1, BLUETOOTH = 2;
    private static final String[] MODES = {"자동 · Wi-Fi 우선", "Wi-Fi만", "블루투스만"};
    private int mode;
    private boolean chooseAnother, resumePairing, quickConnect;
    private AlertDialog settings;
    private WifiSetup pending;
    private String pendingDevice;
    private FpvLink.Frame shown;
    private ImageView video;
    private TextView linkReadout, status, imageStatus;
    private GradientDrawable linkDot;
    private int linkColor;
    private Button connect, stop, cameraChoice;
    private long noFrameSince;
    private AxisView throttle, steer;
    private FrameLayout controls;
    private boolean aiMode, requested, trimMode;
    private AlignmentPanel trim;
    private Button agentButton;
    private TextView agentInfo;
    private LinearLayout agentBar;
    private String aiProblem = "";
    private final Button[] views = new Button[3];
    private int shownView = -2;

    private void stopAgent() {
        requested = false;
        if (link != null) link.agent(0);
    }

    private void addModeControls(FrameLayout root) {
        Button home = button("‹  모드", TEXT, 0xCC19212B);
        home.setOnClickListener(v -> {stopAgent(); dropLink("연결 안 됨"); finish();});
        FrameLayout.LayoutParams top = new FrameLayout.LayoutParams(dp(82),dp(40),Gravity.TOP|Gravity.CENTER_HORIZONTAL);
        top.topMargin = dp(8);
        if (!aiMode) {
            root.addView(home,top);
            if (trimMode) {
                controls.setVisibility(View.GONE);
                trim=new AlignmentPanel(this,root,video);
            }
            return;
        }
        LinearLayout switcher=row();
        switcher.setGravity(Gravity.CENTER);
        switcher.addView(home,new LinearLayout.LayoutParams(dp(74),dp(40)));
        String[] names={"원본","겹침","SEG"};
        for (int i=0;i<3;i++) {
            final int mode=i;
            Button b=button(names[i],TEXT,0xDB19212B);
            b.setTextSize(13);
            b.setPadding(0,0,0,0);
            b.setOnClickListener(v -> {
                if (link!=null && link.segAvailable) link.selectView(mode);
                refresh();
            });
            LinearLayout.LayoutParams cell=new LinearLayout.LayoutParams(dp(56),dp(40));
            cell.leftMargin=dp(4);
            switcher.addView(b,cell);
            views[i]=b;
        }
        top.width=-2;
        root.addView(switcher,top);
        controls.setVisibility(View.GONE);
        agentBar = column();
        agentBar.setGravity(Gravity.CENTER);
        agentBar.setPadding(dp(14),dp(5),dp(14),dp(6));
        agentBar.setBackground(shape(0xE5102029,16));
        if (driveConnect != null) {
            FrameLayout.LayoutParams p = (FrameLayout.LayoutParams)((View)driveConnect.getParent()).getLayoutParams();
            p.bottomMargin = dp(64);
        }
        agentInfo = label("",13,TEXT,true);
        agentInfo.setGravity(Gravity.CENTER);
        agentInfo.setMaxLines(2);
        agentBar.addView(agentInfo,new LinearLayout.LayoutParams(-1,dp(40)));
        agentButton = button("AI 작동 켜기",0xff102029,DRIVE);
        agentButton.setTextSize(18);
        agentButton.setOnClickListener(v -> {
            if (requested) stopAgent();
            else if (running && hasWindowFocus() && link != null && link.controllerReady && !settingsOpen) {
                aiProblem = "";
                requested = true;
                link.startAgent(speed);
            }
            refresh();
        });
        agentBar.addView(agentButton,new LinearLayout.LayoutParams(-1,dp(52)));
        FrameLayout.LayoutParams bottom = new FrameLayout.LayoutParams(dp(330),-2,Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL);
        bottom.bottomMargin = dp(10);
        root.addView(agentBar,bottom);
    }
    private void renderAgent(boolean live) {
        if (!aiMode) return;
        boolean ready = link != null && link.controllerReady && !settingsOpen;
        int current=ready && link.segAvailable ? link.viewMode : -1;
        if (shownView!=current) {
            for (int i=0;i<3;i++) {
                views[i].setEnabled(current>=0);
                views[i].setAlpha(current<0?.5f:1f);
                views[i].setTextColor(i==current?0xff102029:TEXT);
                views[i].setBackground(shape(i==current?DRIVE:0xDB19212B,10));
            }
            shownView=current;
        }
        if (requested && (!ready || link.agentFailed || !live)) {
            aiProblem = link!=null && !link.agentError.isEmpty() ? link.agentError :
                !live ? "영상 끊김" : link != null && link.agentState == 3 ?
                    "보드 AI 서비스 확인" : "제어 응답 확인";
            stopAgent();
        }
        boolean active = requested && link.agentState == 2;
        boolean stopping = !requested && link != null && link.neutralPending;
        String state = stopping ? "정지 명령 확인 중" : active ? "ON  ·  " + link.agentVersion : requested ? "준비 중  ·  전방 46프레임 수집" :
            !aiProblem.isEmpty() ? "OFF  ·  " + aiProblem : !ready ? "OFF  ·  차량 연결 필요" :
            !live ? "OFF  ·  전방 영상 대기" : current>0 ? "OFF  ·  SEG 미리보기  /  모터 정지" : "OFF  ·  전방 왼쪽  /  출력 제한 " + speed + "%";
        setText(agentInfo,state);
        agentInfo.setTextColor(active ? LINK_GOOD : requested ? LINK_SLOW : TEXT);
        agentButton.setEnabled(requested || (!stopping && live && ready));
        agentButton.setAlpha(agentButton.isEnabled()?1f:.5f);
        String title = stopping ? "정지 중" : requested ? "AI 작동 끄기  ·  정지" : "AI 작동 켜기";
        if (!title.contentEquals(agentButton.getText())) {
            agentButton.setText(title);
            agentButton.setBackground(shape(requested ? STOP : DRIVE,10));
        }
    }
    private boolean running, settingsOpen, swapping;
    private int preset, wifiPreset, camera, speed;
    private String disconnected = "연결 안 됨";
    private String deviceName = "";
    private final Runnable tick = new Runnable() {
        @Override public void run() {
            if (!running) return;
            if (carNetwork != null && carNetwork.setup.network == null && SystemClock.elapsedRealtime() >= nextNetworkCheck) {
                nextNetworkCheck = SystemClock.elapsedRealtime() + 750;
                carNetwork.use(joinedCarNetwork());
            }
            if (directRetryAt != 0 && SystemClock.elapsedRealtime() >= directRetryAt) {
                directRetryAt = 0;
                startWifi(directSetup, directAddress);
            }
            if (reconnectAt != 0 && SystemClock.elapsedRealtime() >= reconnectAt) retryVehicle();
            refresh();
            publishInput();
            ui.postDelayed(this, 50);
        }
    };

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        preferences = getSharedPreferences("fpv", MODE_PRIVATE);
        mode = preferences.getInt("connectionMode", AUTO);
        preset = preferences.getInt("quality", 0);
        wifiPreset = preferences.getInt("wifiQuality", 1);
        aiMode = getIntent().getBooleanExtra("ai", false);
        trimMode=getIntent().getBooleanExtra("alignment",false);
        camera = aiMode || trimMode ? 0 : preferences.getInt("camera", 0);
        speed = preferences.getInt("power", 60);
        swapping = preferences.getBoolean("swap", false);
        initialSearch = state == null;
        createDriveScreen();
    }

    @Override protected void onResume() {
        super.onResume();
        visible = this;
        running = true;
        immersive();
        ui.post(tick);
        handleInstallConfirmation();
        if (joining()) {
            resumeDirect();
        } else if (returnFromWifi && (manualDirect || settingsOpen)) {
            returnFromWifi = false;
            if (manualDirect && wifiEnabled()) connectVehicle();
            else if (manualDirect) dropLink("Wi-Fi를 켜 주세요");
            else discoverWifi(true, false);
        } else if (initialSearch) {
            if (Build.VERSION.SDK_INT >= 29 && wifiEnabled() && hasWifiPermission()
                    && preferences.getBoolean("preferDirect", false) && preferences.contains("trustedDirect")) oneTap();
            else if (mode == BLUETOOTH) connectPaired();
            else discoverWifi(false, true);
        }
        initialSearch = false;
        if (resumePairing && (manualDirect || settingsOpen)) {
            resumePairing = false;
            ui.post(() -> {
                if (running && (manualDirect || settingsOpen) && link == null && registering == null) findVehicle(false);
            });
        }
        if (preferences.getBoolean("autoUpdate", true) &&
                System.currentTimeMillis() - preferences.getLong("checkedAt", 0) > 6 * 60 * 60 * 1000L) {
            ui.postDelayed(() -> {
                if (running && link == null && !settingsOpen) Updater.check(this, false);
            }, 1300);
        }
    }

    @Override protected void onPause() {
        stopAgent();
        visible = null;
        running = false;
        ui.removeCallbacks(tick);
        // Android may pause us during Wi-Fi approval. Never retain a live controller.
        if (link != null || directRetryAt != 0 || (!joining() && !returnFromWifi && !resumePairing && !bluetoothPrompt)) dropLink("연결 안 됨");
        super.onPause();
    }

    @Override protected void onDestroy() {
        dropLink("연결 안 됨");
        super.onDestroy();
    }

    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) immersive();
        else if (throttle != null) {
            if (trimMode && link!=null) link.alignmentScreen(false);
            stopAgent();
            throttle.reset();
            steer.reset();
        }
    }

    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION |
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
    }

    private void createDriveScreen() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        video = new ImageView(this);
        video.setScaleType(ImageView.ScaleType.FIT_CENTER);
        video.setContentDescription("차량 카메라 영상");
        root.addView(video, fill());

        controls = new FrameLayout(this);
        controls.setMotionEventSplittingEnabled(true);
        root.addView(controls, fill());
        if (Build.VERSION.SDK_INT >= 29) {
            LinearLayout prompt = column();
            prompt.setGravity(Gravity.CENTER);
            driveConnect = button("차량 연결", 0xFF102029, DRIVE);
            driveConnect.setTextSize(17);
            driveConnect.setOnClickListener(view -> {
                if (manualDirect && (joining() || link != null || registering != null)) dropLink("연결 취소");
                else oneTap();
            });
            prompt.addView(driveConnect, new LinearLayout.LayoutParams(dp(188), dp(54)));
            driveProgress = label("", 13, MUTED, false);
            driveProgress.setGravity(Gravity.CENTER);
            driveProgress.setMaxLines(2);
            prompt.addView(driveProgress, new LinearLayout.LayoutParams(dp(280), dp(44)));
            root.addView(prompt, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        }
        throttle = new AxisView(this, true, this::publishInput);
        steer = new AxisView(this, false, this::publishInput);
        positionLevers();

        linkReadout = label("— ms", 12, TEXT, false);
        linkReadout.setTypeface(Typeface.MONOSPACE);
        linkReadout.setGravity(Gravity.CENTER_VERTICAL);
        linkReadout.setMinWidth(dp(71));
        linkReadout.setPadding(dp(8), 0, dp(8), 0);
        linkReadout.setBackground(shape(0xB319212B, 12));
        linkReadout.setCompoundDrawablePadding(dp(6));
        linkDot = new GradientDrawable();
        linkDot.setShape(GradientDrawable.OVAL);
        linkDot.setBounds(0, 0, dp(8), dp(8));
        linkReadout.setCompoundDrawables(linkDot, null, null, null);
        FrameLayout.LayoutParams leftCorner = new FrameLayout.LayoutParams(-2, dp(28), Gravity.TOP | Gravity.LEFT);
        leftCorner.topMargin = dp(14);
        leftCorner.leftMargin = dp(12);
        root.addView(linkReadout, leftCorner);
        linkReadout.setOnClickListener(view -> {
            if (settingsOpen) return;
            if (link == null && Build.VERSION.SDK_INT >= 29 && mode != BLUETOOTH) oneTap();
            else {
                openSettings();
                if (link == null) {
                    cancelSearch();
                    quickConnect = true;
                    connectVehicle();
                }
            }
        });

        Button menu = button("☰", TEXT, 0xB319212B);
        menu.setTextSize(21);
        menu.setBackground(new InsetDrawable(menu.getBackground(), dp(7)));
        menu.setContentDescription("설정");
        menu.setOnClickListener(view -> openSettings());
        FrameLayout.LayoutParams corner = new FrameLayout.LayoutParams(dp(48), dp(48), Gravity.TOP | Gravity.RIGHT);
        corner.topMargin = dp(4);
        corner.rightMargin = dp(8);
        root.addView(menu, corner);
        addModeControls(root);
        setContentView(root);
        refresh();
    }

    private void positionLevers() {
        controls.removeAllViews();
        int heightDp = getResources().getConfiguration().screenHeightDp;
        int side = Math.max(120, Math.min(206, heightDp - 110));
        addLever(throttle, swapping, 105, side);
        addLever(steer, !swapping, 165, 96);
    }

    private void addLever(AxisView view, boolean right, int width, int height) {
        FrameLayout.LayoutParams place = new FrameLayout.LayoutParams(dp(width), dp(height),
                Gravity.BOTTOM | (right ? Gravity.RIGHT : Gravity.LEFT));
        place.setMargins(dp(26), 0, dp(26), dp(14));
        controls.addView(view, place);
    }

    private void oneTap() {
        if (!running || Updater.installing || Build.VERSION.SDK_INT < 29) return;
        if (manualDirect && (joining() || registering != null || bluetoothPrompt || returnFromWifi)) return;
        dropLink("차량 Wi-Fi 찾는 중…");
        manualDirect = quickConnect = true;
        connectVehicle();
    }

    private void connectVehicle() {
        if (Updater.installing || !running || (!settingsOpen && !manualDirect) || link != null || registering != null) return;
        clearRetry();
        chooseAnother = false;
        if (joining()) return;
        if (manualDirect && wifiEnabled() && requestKnownCar()) return;
        if ((manualDirect && wifiEnabled()) || (!manualDirect && mode == BLUETOOTH)) {
            findVehicle(true);
            return;
        }
        android.net.wifi.WifiManager wifi = getApplicationContext().getSystemService(android.net.wifi.WifiManager.class);
        if (wifi != null && !wifi.isWifiEnabled()) {
            if (!manualDirect && mode == AUTO && Build.VERSION.SDK_INT < 29 && connectPaired()) return;
            if (Build.VERSION.SDK_INT < 29 && wifi.setWifiEnabled(true)) {
                discoverWifi(true, false);
                return;
            }
            returnFromWifi = true;
            Intent panel = new Intent(Build.VERSION.SDK_INT >= 29 ? Settings.Panel.ACTION_WIFI : Settings.ACTION_WIFI_SETTINGS);
            if (panel.resolveActivity(getPackageManager()) == null) panel = new Intent(Settings.ACTION_WIFI_SETTINGS);
            startActivity(panel);
            return;
        }
        discoverWifi(false, false);
    }

    private void cancelSearch() {
        if (discovery != null) discovery.cancel();
        discovery = null;
    }

    private void discoverWifi(boolean wait, boolean silent) {
        if (!running || link != null || registering != null || Updater.installing) return;
        cancelSearch();
        if (previousLink == null && tryJoinedCar()) return;
        VehicleDiscovery scan = new VehicleDiscovery();
        discovery = scan;
        disconnected = "같은 Wi-Fi에서 차량 찾는 중…";
        refresh();
        String previous = preferences.getString("lastHost", preferences.getString("wifiHost", ""));
        android.net.ConnectivityManager manager = getSystemService(android.net.ConnectivityManager.class);
        new Thread(() -> {
            java.util.Map<String, WifiSetup> vehicles = scan.search(manager, previous, wait);
            ui.post(() -> {
                if (discovery != scan) return;
                discovery = null;
                if (!running || link != null || registering != null || Updater.installing) return;
                disconnected = "연결 안 됨";
                if (previousLink != null) {
                    for (WifiSetup car : vehicles.values()) {
                        if (previousLink.matches(car)) {
                            startWifi(car, null);
                            return;
                        }
                    }
                    scheduleRetry(previousLink);
                } else if (vehicles.size() == 1) {
                    WifiSetup car = vehicles.values().iterator().next();
                    startWifi(car, null);
                } else if (vehicles.size() > 1) {
                    if (!settingsOpen) openSettings();
                    String[] names = vehicles.keySet().toArray(new String[0]);
                    new AlertDialog.Builder(this).setTitle("차량이 여러 대예요")
                            .setItems(names, (d, i) -> startWifi(vehicles.get(names[i]), null))
                            .setNegativeButton("취소", null).show();
                } else if (silent && Build.VERSION.SDK_INT >= 29) {
                    // Keep the single connect action available instead of grabbing Bluetooth at startup.
                    refresh();
                } else if (mode != BLUETOOTH && connectPaired()) {
                    return;
                } else if (!silent && settingsOpen) {
                    legacyConnection();
                }
            });
        }, "fpv-find").start();
    }

    // Automatic fallback must not open Android settings or pick an arbitrary paired device.
    private boolean connectPaired() {
        if (joining() || (mode == WIFI && Build.VERSION.SDK_INT < 29) || !running || link != null || Updater.installing || registering != null) return false;
        if (Build.VERSION.SDK_INT >= 31 &&
                checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED)
            return false;
        try {
            BluetoothManager manager = getSystemService(BluetoothManager.class);
            BluetoothAdapter adapter = manager == null ? null : manager.getAdapter();
            if (adapter == null || !adapter.isEnabled()) return false;
            String saved = preferences.getString("wifiDevice", "");
            BluetoothDevice single = null;
            int count = 0;
            for (BluetoothDevice device : adapter.getBondedDevices()) {
                if (device.getAddress().equals(saved)) {
                    preferDirect(device);
                    return true;
                }
                if (nameOf(device).replace(" ", "").replace("-", "").equalsIgnoreCase("ventunoq")) {
                    single = device;
                    count++;
                }
            }
            if (count == 1 && saved.isEmpty()) {
                preferDirect(single);
                return true;
            }
        } catch (SecurityException ignored) { }
        return false;
    }

    private void clearRetry() {
        previousLink = null;
        reconnectUntil = reconnectAt = 0;
        reconnects = 0;
    }

    private void scheduleRetry(FpvLink lost) {
        long now = SystemClock.elapsedRealtime();
        if (!running || now >= reconnectUntil || Updater.installing) {
            clearRetry();
            disconnected = "차량 전원과 연결을 확인하세요";
            return;
        }
        previousLink = lost;
        reconnectAt = now + Math.min(5000, 900 + reconnects++ * 700);
        disconnected = "같은 차량에 다시 연결 중…";
    }

    private void retryVehicle() {
        reconnectAt = 0;
        if (previousLink == null || !running || link != null || registering != null || Updater.installing ||
                SystemClock.elapsedRealtime() >= reconnectUntil) {
            clearRetry();
            return;
        }
        if (previousLink.isWifi()) discoverWifi(false, true);
        else {
            try { startBluetooth(previousLink.bluetoothDevice()); }
            catch (SecurityException denied) { dropLink("블루투스 권한을 확인하세요"); }
        }
    }

    private void legacyConnection() {
        String key = preferences.getString("wifiKey", "");
        String host = preferences.getString("wifiHost", "");
        if (mode != BLUETOOTH && key.matches("[A-Za-z0-9_-]{64}") && !host.isEmpty()) {
            startWifi(new WifiSetup(host, key), null);
        } else if (mode == AUTO) {
            findVehicle(true);
        } else {
            dropLink("차량과 같은 Wi-Fi에 연결한 뒤 다시 눌러 주세요");
        }
    }

    private void pairingSettings() {
        resumePairing = true;
        startActivity(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS));
    }

    private void findVehicle(boolean offerSettings) {
        if (Updater.installing || !running || (!settingsOpen && !manualDirect) || link != null || registering != null) return;
        if (Build.VERSION.SDK_INT >= 31 &&
                checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED) {
            if (offerSettings) {
                bluetoothPrompt = true;
                requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, CONNECT_PERMISSION);
            }
            else dropLink("주변 기기 권한을 허용하세요");
            return;
        }
        BluetoothManager bluetooth = getSystemService(BluetoothManager.class);
        BluetoothAdapter adapter = bluetooth == null ? null : bluetooth.getAdapter();
        if (adapter == null) {
            dropLink("이 폰은 블루투스를 지원하지 않아요");
            return;
        }
        if (!adapter.isEnabled()) {
            if (offerSettings && manualDirect) {
                resumePairing = true;
                startActivity(new Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE));
            } else {
                dropLink("블루투스를 켜 주세요");
                if (offerSettings) pairingSettings();
            }
            return;
        }
        List<BluetoothDevice> devices = new ArrayList<>(adapter.getBondedDevices());
        String saved = preferences.getString("wifiDevice", "");
        List<BluetoothDevice> cars = new ArrayList<>();
        for (BluetoothDevice device : devices) {
            if (!chooseAnother && saved.equals(device.getAddress())) {
                useDevice(device);
                return;
            }
            if (nameOf(device).replace(" ", "").replace("-", "").equalsIgnoreCase("ventunoq")) {
                cars.add(device);
            }
        }
        if (!chooseAnother && cars.size() == 1 && saved.isEmpty()) {
            useDevice(cars.get(0));
            return;
        }
        if (cars.isEmpty() && !chooseAnother) {
            if (!offerSettings) {
                dropLink("블루투스에서 ventunoq를 선택하세요");
                return;
            }
            if (manualDirect) {
                toast("첫 등록만 블루투스에서 ventunoq를 선택하세요");
                pairingSettings();
                return;
            }
            new AlertDialog.Builder(this).setTitle("처음 한 번만 연결하세요")
                    .setMessage("블루투스 목록에서 ventunoq를 누른 뒤 이 앱으로 돌아오세요.")
                    .setPositiveButton("블루투스 열기", (view, which) -> pairingSettings())
                    .setNegativeButton("취소", null).show();
            return;
        }
        List<BluetoothDevice> list = chooseAnother ? devices : cars;
        list.sort(Comparator.comparing(this::nameOf, String.CASE_INSENSITIVE_ORDER));
        CharSequence[] names = new CharSequence[list.size()];
        for (int i = 0; i < list.size(); i++)
            names[i] = nameOf(list.get(i)) + "  ·  " + list.get(i).getAddress();
        new AlertDialog.Builder(this).setTitle("차량 선택")
                .setNegativeButton("취소", null)
                .setNeutralButton("블루투스 열기", (view, which) -> pairingSettings())
                .setItems(names, (view, index) -> useDevice(list.get(index))).show();
    }

    private void useDevice(BluetoothDevice device) {
        if (!running || (!settingsOpen && !manualDirect) || link != null || registering != null || Updater.installing) return;
        preferDirect(device);
    }

    private void startBluetooth(BluetoothDevice device) {
        deviceName = nameOf(device);
        pendingDevice = device.getAddress();
        link = new FpvLink(device, selection(false));
        link.start();
        refresh();
    }

    private boolean joining() {
        return awaitingWifiPermission != null || directPermission != null || directRetryAt != 0 ||
                (carNetwork != null && link == null);
    }

    private boolean wifiEnabled() {
        android.net.wifi.WifiManager wifi = getApplicationContext().getSystemService(android.net.wifi.WifiManager.class);
        return wifi != null && wifi.isWifiEnabled();
    }

    // A manually joined, internet-free AP may not be Android's default network.
    // The address selects a route only. The Bluetooth-provided TLS pin still authenticates the board.
    private android.net.Network joinedCarNetwork() {
        android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
        if (cm == null) return null;
        for (android.net.Network net : cm.getAllNetworks()) {
            android.net.NetworkCapabilities caps = cm.getNetworkCapabilities(net);
            if (caps == null || !caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI)) continue;
            if (CarNetwork.hasCarAddress(cm.getLinkProperties(net))) return net;
        }
        return null;
    }

    // A saved car can be requested while the phone is on mobile data or another Wi-Fi.
    // Do not require an existing route or a Bluetooth socket for this path.
    private boolean requestKnownCar() {
        String address = preferences.getString("wifiDevice", "");
        WifiSetup saved = TrustedCar.load(preferences, address);
        if (saved == null) return false;
        usingSaved = true;
        directAddress = address;
        if (joinedCarNetwork() != null || hasWifiPermission()) {
            joinDirect(saved, null, address);
        } else {
            awaitingWifiPermission = saved;
            askWifiPermission();
        }
        return true;
    }

    private boolean tryJoinedCar() {
        if (Build.VERSION.SDK_INT < 29 || Updater.installing || !running || link != null || joining()) return false;
        android.net.Network net = joinedCarNetwork();
        if (net == null) return false;
        String address = preferences.getString("wifiDevice", "");
        WifiSetup trusted = TrustedCar.load(preferences, address);
        if (trusted != null) {
            trusted.network = net;
            usingSaved = true;
            directAddress = address;
            startWifi(trusted, address);
            return true;
        }
        if (manualDirect) return false;
        return connectPaired();
    }

    private void retryDirect() {
        // Reusing a connection always starts with a fresh neutral handshake.
        link.close();
        link = null;
        pending = null;
        throttle.reset();
        steer.reset();
        noFrameSince = 0;
        shown = null;
        video.setImageDrawable(null);
        if (running && !Updater.installing && directRetries < 2) {
            directRetryAt = SystemClock.elapsedRealtime() + (++directRetries * 600L);
            disconnected = "전용 Wi-Fi 다시 연결 중…";
            return;
        }
        if (usingSaved && running && !Updater.installing) {
            boolean forced = manualDirect;
            dropLink("차량 인증 정보 다시 확인 중…");
            manualDirect = forced;
            if (forced) findVehicle(true);
            else if (!connectPaired()) dropLink("블루투스를 켜고 차량 전용 Wi-Fi를 다시 선택하세요");
        } else fallback(directDevice);
    }

    private boolean hasWifiPermission() {
        return checkSelfPermission(Build.VERSION.SDK_INT >= 33 ? Manifest.permission.NEARBY_WIFI_DEVICES :
                Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    private void preferDirect(BluetoothDevice device) {
        if (!manualDirect && mode == BLUETOOTH) {
            startBluetooth(device);
        } else if (Build.VERSION.SDK_INT < 29 || !wifiEnabled()) {
            if (manualDirect) dropLink("Android 10 이상에서 Wi-Fi를 켜 주세요");
            else if (mode == AUTO) startBluetooth(device);
            else registerWifi(device, false);
        } else if (joinedCarNetwork() != null || hasWifiPermission()) {
            registerWifi(device, true);
        } else if (!manualDirect && preferences.getBoolean("wifiAsked", false)) {
            fallback(device);
        } else {
            directPermission = device;
            askWifiPermission();
        }
    }

    private void askWifiPermission() {
        permissionAnswered = false;
        preferences.edit().putBoolean("wifiAsked", true).apply();
        String[] ask = Build.VERSION.SDK_INT >= 33 ?
                new String[]{Manifest.permission.NEARBY_WIFI_DEVICES} :
                new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION};
        requestPermissions(ask, WIFI_PERMISSION);
    }

    private void resumeDirect() {
        if (!running || link != null || directRetryAt != 0) return;
        if (awaitingWifiPermission != null && permissionAnswered) {
            WifiSetup saved = awaitingWifiPermission;
            awaitingWifiPermission = null;
            permissionAnswered = false;
            if (hasWifiPermission()) joinDirect(saved, null, directAddress);
            else dropLink("차량 연결에 주변 기기 권한이 필요합니다");
        } else if (directPermission != null && permissionAnswered) {
            BluetoothDevice device = directPermission;
            directPermission = null;
            permissionAnswered = false;
            if (hasWifiPermission()) registerWifi(device, true);
            else fallback(device);
        } else if (carNetwork != null && carNetwork.setup.network != null) {
            startWifi(carNetwork.setup, directAddress);
        }
    }

    private void fallback(BluetoothDevice device) {
        boolean bluetooth = mode == AUTO && !manualDirect && device != null && running &&
                !Updater.installing && joinedCarNetwork() == null;
        dropLink("전용 Wi-Fi 연결 실패 · Wi-Fi와 주변 기기 권한을 확인하세요");
        if (bluetooth) {
            try { startBluetooth(device); }
            catch (SecurityException e) { dropLink("블루투스 권한을 확인하세요"); }
        }
    }

    private void joinDirect(WifiSetup setup, BluetoothDevice device, String address) {
        directAddress = address;
        directDevice = device;
        setup.network = joinedCarNetwork();
        if (setup.network != null) {
            startWifi(setup, address);
            return;
        }
        disconnected = setup.ssid + " 연결 중…";
        carNetwork = new CarNetwork(getSystemService(android.net.ConnectivityManager.class), setup);
        refresh();
        carNetwork.request(ui, new CarNetwork.Listener() {
            @Override public void ready() { resumeDirect(); }
            @Override public void failed() { fallback(device); }
        });
    }

    private void registerWifi(BluetoothDevice device, boolean direct) {
        if (!running || Updater.installing || registering != null || link != null) return;
        final BluetoothSocket socket;
        try {
            socket = device.createRfcommSocketToServiceRecord(FpvLink.SERVICE);
        } catch (IOException | SecurityException error) {
            dropLink("블루투스 연결을 확인하세요");
            return;
        }
        registering = socket;
        disconnected = "차량 찾는 중…";
        refresh();
        ui.postDelayed(() -> {
            if (registering == socket) dropLink("차량이 응답하지 않아요. 전원을 확인하세요");
        }, 12000);
        new Thread(() -> {
            boolean connected = false;
            try (BluetoothSocket channel = socket) {
                channel.connect();
                connected = true;
                WifiSetup setup = WifiSetup.request(channel.getInputStream(), channel.getOutputStream(), direct);
                String address = device.getAddress();
                ui.post(() -> {
                    if (registering != socket) return;
                    registering = null;
                    if (direct) joinDirect(setup, device, address);
                    else startWifi(setup, address);
                });
            } catch (IOException | SecurityException error) {
                boolean reached = connected;
                ui.post(() -> {
                    if (registering != socket) return;
                    registering = null;
                    if (direct && reached && mode == WIFI && !manualDirect && settingsOpen && joinedCarNetwork() == null) {
                        registerWifi(device, false);
                    } else if (reached && mode == AUTO && running) {
                        fallback(device);
                    } else {
                        dropLink(reached ? "차량에서 Wi-Fi 정보를 받지 못했어요" :
                                "블루투스 연결 실패. 차량 전원과 거리를 확인하세요");
                    }
                });
            }
        }, "fpv-register").start();
    }

    private void startWifi(WifiSetup setup, String address) {
        if (!running || (!settingsOpen && setup.network == null) || Updater.installing || link != null) return;
        if (setup.ssid != null) directSetup = setup;
        pending = setup;
        pendingDevice = address;
        deviceName = "VENTUNO Q";
        link = new FpvLink(setup, selection(true));
        link.start();
        refresh();
    }

    private String nameOf(BluetoothDevice device) {
        String name = device.getName();
        return name == null || name.trim().isEmpty() ? "이름 없는 기기" : name;
    }

    @Override public void onRequestPermissionsResult(int request, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(request, permissions, results);
        if (request == WIFI_PERMISSION) {
            if (directPermission != null || awaitingWifiPermission != null) {
                permissionAnswered = true;
                resumeDirect();
            }
            return;
        }
        if (request != CONNECT_PERMISSION || !bluetoothPrompt) return;
        bluetoothPrompt = false;
        if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) {
            if (running) findVehicle(true);
            else resumePairing = true;
        }
        else dropLink("차량 연결에 주변 기기 권한이 필요합니다.");
    }

    private int selection(boolean wifi) {
        if (aiMode || trimMode) return wifi ? 3 : 0;
        return (wifi ? wifiPreset : preset) * 3 + camera;
    }

    private void publishInput() {
        if (link != null) {
            if (trimMode) {
                link.alignmentScreen(running && hasWindowFocus() && !settingsOpen);
            } else if (aiMode) {
                link.input(0,0);
                link.agent(requested && running && hasWindowFocus() && !settingsOpen ? speed : 0);
            } else link.input(settingsOpen ? 0 : throttle.value() * speed / 100, settingsOpen ? 0 : steer.value());
        }
    }

    private void dropLink(String message) {
        if (requested) aiProblem = "연결 종료 · 보드 버전 확인";
        stopAgent();
        clearRetry();
        cancelSearch();
        if (carNetwork != null) carNetwork.release();
        carNetwork = null;
        directPermission = directDevice = null;
        awaitingWifiPermission = null;
        resumePairing = returnFromWifi = bluetoothPrompt = quickConnect = false;
        directAddress = null;
        directRetryAt = directRetries = 0;
        directSetup = null;
        usingSaved = false;
        manualDirect = permissionAnswered = false;
        if (registering != null) {
            try { registering.close(); } catch (IOException ignored) {}
            registering = null;
        }
        pending = null;
        noFrameSince = 0;
        FpvLink disconnect = link;
        link = null;
        if (disconnect != null) disconnect.close();
        disconnected = message;
        throttle.reset();
        steer.reset();
        shown = null;
        video.setImageDrawable(null);
        refresh();
    }

    private void refresh() {
        if (link != null) {
            link.checkConnectTimeout();
            if (link.resetControls) {
                throttle.reset();
                steer.reset();
                link.releaseControls();
            }
            if (link.controllerReady && previousLink != null) clearRetry();
            if (!link.isWifi() && link.controllerReady && pendingDevice != null) {
                preferences.edit().putString("wifiDevice", pendingDevice).apply();
                pendingDevice = null;
            }
            if (pending != null && link.lastAckAt != 0) {
                if (pending.ssid != null) {
                    directRetries = 0;
                    if (!usingSaved) {
                        WifiSetup verified = pending;
                        String address = pendingDevice;
                        new Thread(() -> TrustedCar.save(preferences, address, verified), "fpv-save").start();
                    }
                    preferences.edit().putString("wifiDevice", pendingDevice).putBoolean("preferDirect", true).apply();
                } else if (pending.network != null) {
                    preferences.edit().putString("lastHost", pending.host).apply();
                } else if (pendingDevice != null) {
                    preferences.edit().putString("wifiDevice", pendingDevice)
                            .putString("wifiHost", pending.host).putString("wifiKey", pending.key).apply();
                }
                pending = null;
            }
            if (link.isClosed()) {
                if (directSetup != null) {
                    retryDirect();
                    return;
                }
                FpvLink lost = link;
                boolean retrying = previousLink != null;
                boolean initial = lost.isWifi() && lost.lastAckAt == 0 && running && !retrying;
                long deadline = retrying ? reconnectUntil : SystemClock.elapsedRealtime() + 90000;
                int attempts = reconnects;
                dropLink(lost.error == null ? "연결 끊김" : lost.error);
                if (running && (retrying || lost.lastAckAt != 0)) {
                    reconnectUntil = deadline;
                    reconnects = attempts;
                    scheduleRetry(lost);
                } else if (initial && mode == AUTO && !connectPaired() && settingsOpen) {
                    findVehicle(true);
                }
                return;
            }
        }
        updateLinkReadout();
        if (driveConnect != null) {
            boolean visible = !settingsOpen && (link == null || (manualDirect && link.lastAckAt == 0));
            ((View) driveConnect.getParent()).setVisibility(visible ? View.VISIBLE : View.GONE);
            boolean waiting = manualDirect && (joining() || registering != null || link != null);
            setText(driveConnect, waiting ? "연결 취소" : "차량 연결");
            String progress = link != null ? "차량 응답 확인 중…" : disconnected;
            setText(driveProgress, discovery != null || "연결 안 됨".equals(progress) ? "" : progress);
        }
        boolean ready = link != null && link.controllerReady && !settingsOpen;
        boolean wifi = link != null && link.isWifi();
        if (!ready) {
            throttle.reset();
            steer.reset();
        }
        throttle.setEnabled(ready && !aiMode && !trimMode);
        steer.setEnabled(ready && !aiMode && !trimMode);
        FpvLink.Frame frame = link == null ? null : link.frame;
        boolean live = frame != null && frame.selection == selection(wifi) &&
                SystemClock.elapsedRealtime() - frame.time < 1300;
        renderAgent(live);
        if (trim!=null) trim.update(link,ready,live);
        if (live || camera == 0 || link == null || !link.controllerReady) {
            noFrameSince = 0;
        } else if (noFrameSince == 0) {
            noFrameSince = SystemClock.elapsedRealtime();
        } else if (SystemClock.elapsedRealtime() - noFrameSince >= 3500) {
            // Never show the front camera as if it were the rear view.
            noFrameSince = 0;
            throttle.reset();
            steer.reset();
            link.input(0, 0);
            camera = 0;
            link.select(selection(wifi));
            preferences.edit().putInt("camera", camera).apply();
            if (cameraChoice != null) cameraChoice.setText(CAMERAS[camera]);
            toast("선택한 영상이 없어 전방 CAMERA0으로 전환했어요");
        }
        if (live && shown != frame) {
            shown = frame;
            video.setImageBitmap(frame.image);
        } else if (!live && shown != null) {
            shown = null;
            video.setImageDrawable(null);
        }
        if (quickConnect && link != null && link.controllerReady) {
            quickConnect = false;
            if (settingsOpen && settings != null) {
                settings.dismiss();
                return;
            }
        }
        if (settingsOpen) {
            boolean connected = link != null && link.controllerReady;
            String transport = directSetup != null ? "전용 Wi-Fi" : wifi ? "Wi-Fi" : "블루투스";
            setText(status, link == null ? disconnected : connected ? transport + " · " + deviceName :
                    link.lastAckAt == 0 ? transport + " 연결 중" : "STM32 확인 중");
            status.setTextColor(connected ? DRIVE : MUTED);
            setText(connect, joining() || registering != null || discovery != null || reconnectAt != 0 ? "취소" : link == null ? "차량 연결" : "연결 해제");
            stop.setEnabled(link != null || previousLink != null || discovery != null || registering != null || joining());
            setText(imageStatus, live ? "CAMERA" + camera + " · 수신 중" :
                    link == null ? "" : "CAMERA" + camera + " · 영상 대기");
            imageStatus.setVisibility(link == null ? View.GONE : View.VISIBLE);
        }
    }

    private void updateLinkReadout() {
        long ackAt = link == null ? 0 : link.lastAckAt;
        long silence = ackAt == 0 ? 0 : SystemClock.elapsedRealtime() - ackAt;
        boolean ready = link != null && link.controllerReady;
        int rtt = ready && silence < LINK_STALE_MS ? link.commandRttMs : -1;
        int color;
        String description;
        if (joining() || discovery != null || registering != null || reconnectAt != 0) {
            color = LINK_SLOW;
            description = "차량 찾는 중";
        } else if (link == null || silence >= LINK_STALE_MS || (ackAt != 0 && !ready)) {
            color = LINK_LOST;
            description = link == null ? "눌러서 차량 연결" : "차량 응답 없음";
        } else if (rtt < 0 || rtt >= LINK_WARNING_MS || silence >= LINK_WARNING_MS) {
            color = LINK_SLOW;
            description = ready ? "연결 불안정" : "차량 연결 중";
        } else {
            color = LINK_GOOD;
            description = "연결 안정";
        }
        if (linkColor != color) {
            linkColor = color;
            linkDot.setColor(color);
        }
        setText(linkReadout, rtt < 0 ? "— ms" : rtt + " ms");
        String accessibility = rtt < 0 ? description : description + ", 왕복 " + rtt + "밀리초";
        if (!accessibility.equals(linkReadout.getContentDescription())) {
            linkReadout.setContentDescription(accessibility);
        }
    }

    private void openSettings() {
        if (settingsOpen) return;
        if (trimMode && link!=null) link.alignmentScreen(false);
        stopAgent();
        settingsOpen = true;
        throttle.reset();
        steer.reset();
        publishInput();
        ScrollView scroll = new ScrollView(this);
        LinearLayout body = column();
        body.setPadding(dp(20), 0, dp(20), dp(14));
        scroll.addView(body);

        LinearLayout connection = row();
        connection.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout monitor = column();
        status = label("", 14, MUTED, true);
        status.setMaxLines(2);
        status.setEllipsize(android.text.TextUtils.TruncateAt.END);
        monitor.addView(status);
        imageStatus = label("", 11, MUTED, false);
        monitor.addView(imageStatus);
        connection.addView(monitor, new LinearLayout.LayoutParams(0, -2, 1));
        connect = button("차량 연결", DRIVE, 0xFF243841);
        connect.setOnClickListener(view -> {
            if (joining() || registering != null || discovery != null || reconnectAt != 0) dropLink("연결 취소");
            else if (link == null && mode == AUTO && Build.VERSION.SDK_INT >= 29) oneTap();
            else if (link == null) connectVehicle();
            else dropLink("연결 해제");
        });
        connection.addView(connect, actionSlot(92));
        stop = button("정지", STOP, 0xFF47272C);
        stop.setOnClickListener(view -> dropLink("정지 · 다시 연결하세요"));
        connection.addView(stop, actionSlot(60));
        body.addView(connection, new LinearLayout.LayoutParams(-1, dp(50)));

        Button transport = button(MODES[mode], TEXT, PANEL);
        transport.setOnClickListener(view -> {
            if (link != null || joining() || registering != null || discovery != null || previousLink != null) {
                toast("먼저 연결을 해제하세요");
                return;
            }
            chooseSetting("연결 방식", MODES, mode, value -> {
                mode = value;
                preferences.edit().putInt("connectionMode", mode).putBoolean("preferDirect", false).apply();
                transport.setText(MODES[mode]);
            });
        });
        setting(body, "연결 방식", transport);
        if (Build.VERSION.SDK_INT >= 29) {
            Button direct = button("차량 전용 Wi-Fi 연결", DRIVE, PANEL);
            direct.setOnClickListener(view -> {
                if (directSetup != null && link != null && link.controllerReady) {
                    settings.dismiss();
                    return;
                }
                oneTap();
            });
            body.addView(direct, new LinearLayout.LayoutParams(-1, dp(46)));
        }

        Switch swap = new Switch(this);
        swap.setText("레버 위치 바꾸기");
        swap.setChecked(swapping);
        swap.setOnCheckedChangeListener((view, checked) -> {
            swapping = checked;
            preferences.edit().putBoolean("swap", checked).apply();
            positionLevers();
        });
        body.addView(swap, new LinearLayout.LayoutParams(-1, dp(51)));
        Button quality = button(FpvLink.PRESETS[preset], TEXT, PANEL);
        quality.setOnClickListener(view -> chooseSetting("영상 화질", FpvLink.PRESETS, preset, value -> {
            preset = value;
            if (link != null) link.select(selection(link.isWifi()));
            preferences.edit().putInt("quality", preset).apply();
            quality.setText(FpvLink.PRESETS[preset]);
        }));
        setting(body, "블루투스 화질", quality);
        Button wifiQuality = button(FpvLink.WIFI_PRESETS[wifiPreset], TEXT, PANEL);
        wifiQuality.setOnClickListener(view -> chooseSetting("Wi-Fi 화질", FpvLink.WIFI_PRESETS, wifiPreset, value -> {
            wifiPreset = value;
            if (link != null) link.select(selection(link.isWifi()));
            preferences.edit().putInt("wifiQuality", wifiPreset).apply();
            wifiQuality.setText(FpvLink.WIFI_PRESETS[wifiPreset]);
        }));
        setting(body, "Wi-Fi 화질", wifiQuality);
        Button source = button(CAMERAS[camera], TEXT, PANEL);
        source.setEnabled(!aiMode && !trimMode);
        quality.setEnabled(!aiMode && !trimMode);
        wifiQuality.setEnabled(!aiMode && !trimMode);
        swap.setEnabled(!aiMode && !trimMode);
        cameraChoice = source;
        source.setOnClickListener(view -> chooseSetting("차량 카메라", CAMERAS, camera, value -> {
            noFrameSince = 0;
            camera = value;
            if (link != null) link.select(selection(link.isWifi()));
            preferences.edit().putInt("camera", camera).apply();
            source.setText(CAMERAS[camera]);
        }));
        setting(body, "차량 카메라", source);
        TextView power = label("최대 구동 출력 · " + speed + "%", 14, TEXT, true);
        SeekBar limit = new SeekBar(this);
        limit.setMax(80);
        limit.setProgress(speed - 20);
        limit.setContentDescription("최대 구동 출력");
        limit.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar bar, int value, boolean user) {
                speed = value + 20;
                power.setText("최대 구동 출력 · " + speed + "%");
                preferences.edit().putInt("power", speed).apply();
            }
            @Override public void onStartTrackingTouch(SeekBar bar) {}
            @Override public void onStopTrackingTouch(SeekBar bar) {}
        });
        body.addView(power);
        body.addView(limit, new LinearLayout.LayoutParams(-1, dp(42)));

        Button another = button("다른 차량 선택", TEXT, PANEL);
        another.setOnClickListener(view -> {
            if (link != null || joining() || registering != null || discovery != null || previousLink != null) {
                toast("먼저 연결을 해제하세요");
                return;
            }
            chooseAnother = true;
            findVehicle(true);
        });
        body.addView(another, new LinearLayout.LayoutParams(-1, dp(46)));

        Switch auto = new Switch(this);
        auto.setText("앱 실행 시 자동 업데이트");
        auto.setChecked(preferences.getBoolean("autoUpdate", true));
        auto.setOnCheckedChangeListener((view, checked) -> {
            preferences.edit().putBoolean("autoUpdate", checked).apply();
            if (checked) Updater.check(this, false);
        });
        body.addView(auto, new LinearLayout.LayoutParams(-1, dp(48)));
        Button update = button("업데이트 확인", TEXT, PANEL);
        update.setOnClickListener(view -> Updater.check(this, true));
        setting(body, "앱 버전 " + Updater.version(this), update);
        if (!getPackageManager().canRequestPackageInstalls()) {
            Button permission = button("업데이트 설치 허용", DRIVE, PANEL);
            permission.setOnClickListener(view -> Updater.openInstallPermission(this));
            body.addView(permission, new LinearLayout.LayoutParams(-1, dp(50)));
        }

        settings = new AlertDialog.Builder(this).setTitle("설정").setView(scroll).setPositiveButton("닫기", null)
                .setOnDismissListener(dialog -> {
                    if (joining() || registering != null || discovery != null) dropLink("연결 취소");
                    settingsOpen = quickConnect = resumePairing = returnFromWifi = false;
                    settings = null;
                    status = imageStatus = null;
                    cameraChoice = connect = stop = null;
                    refresh();
                }).show();
        refresh();
    }

    private interface Changed { void apply(int index); }

    private void chooseSetting(String title, String[] items, int current, Changed changed) {
        new AlertDialog.Builder(this).setTitle(title).setSingleChoiceItems(items, current, (dialog, index) -> {
            changed.apply(index);
            dialog.dismiss();
        }).setNegativeButton("취소", null).show();
    }

    private void setting(LinearLayout body, String name, View control) {
        LinearLayout line = row();
        line.setGravity(Gravity.CENTER_VERTICAL);
        line.addView(label(name, 14, TEXT, false), new LinearLayout.LayoutParams(0, -2, 1));
        line.addView(control, new LinearLayout.LayoutParams(dp(254), dp(46)));
        body.addView(line, new LinearLayout.LayoutParams(-1, dp(54)));
    }

    SharedPreferences preferences() {
        return preferences;
    }

    boolean canUpdate() {
        return running && !joining() && link == null && registering == null && discovery == null && previousLink == null;
    }

    void handleInstallConfirmation() {
        Intent approval = UpdateReceiver.takeApproval();
        if (approval != null && running) startActivity(approval);
    }

    void toast(String text) {
        android.widget.Toast.makeText(this, text, android.widget.Toast.LENGTH_SHORT).show();
    }

    private LinearLayout row() { return new LinearLayout(this); }
    private LinearLayout column() {
        LinearLayout list = row();
        list.setOrientation(LinearLayout.VERTICAL);
        return list;
    }
    private FrameLayout.LayoutParams fill() { return new FrameLayout.LayoutParams(-1, -1); }

    private LinearLayout.LayoutParams actionSlot(int width) {
        LinearLayout.LayoutParams slot = new LinearLayout.LayoutParams(dp(width), dp(42));
        slot.leftMargin = dp(6);
        return slot;
    }

    private TextView label(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return view;
    }

    private void setText(TextView view, String next) {
        if (!next.contentEquals(view.getText())) view.setText(next);
    }

    private Button button(String title, int foreground, int background) {
        Button view = new Button(this);
        view.setAllCaps(false);
        view.setText(title);
        view.setTextSize(14);
        view.setTextColor(foreground);
        view.setMinHeight(0);
        view.setMinimumHeight(0);
        view.setPadding(dp(6), 0, dp(6), 0);
        view.setBackground(new RippleDrawable(ColorStateList.valueOf(0x35FFFFFF), shape(background, 10), null));
        return view;
    }

    private GradientDrawable shape(int color, int radius) {
        GradientDrawable fill = new GradientDrawable();
        fill.setColor(color);
        fill.setCornerRadius(dp(radius));
        return fill;
    }

    private int dp(int size) {
        return Math.round(size * getResources().getDisplayMetrics().density);
    }
}
