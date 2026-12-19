package lab.ircv.ventuno.fpv;

import android.net.ConnectivityManager;
import android.net.MacAddress;
import android.net.LinkProperties;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.net.wifi.WifiNetworkSpecifier;
import android.os.Handler;

// Loaded only on API 29+. Never redirect other traffic (including updates) to the car.
final class CarNetwork extends ConnectivityManager.NetworkCallback {
    interface Listener {
        void ready();
        void failed();
    }

    private final ConnectivityManager manager;
    private Listener listener;
    final WifiSetup setup;

    CarNetwork(ConnectivityManager manager, WifiSetup setup) {
        this.manager = manager;
        this.setup = setup;
    }

    void request(Handler ui, Listener target) {
        listener = target;
        try {
            WifiNetworkSpecifier.Builder targetAp = new WifiNetworkSpecifier.Builder().setSsid(setup.ssid);
            if (setup.bssid != null) targetAp.setBssid(MacAddress.fromString(setup.bssid));
            WifiNetworkSpecifier ap = targetAp.build();
            NetworkRequest request = new NetworkRequest.Builder()
                    .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                    .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    .setNetworkSpecifier(ap).build();
            manager.requestNetwork(request, this, ui, 45000);
            ui.postDelayed(() -> {
                if (listener != null && setup.network == null) listener.failed();
            }, 50000);
        } catch (RuntimeException e) {
            target.failed();
        }
    }

    static boolean hasCarAddress(LinkProperties props) {
        if (props == null) return false;
        for (android.net.LinkAddress addr : props.getLinkAddresses()) {
            byte[] ip = addr.getAddress().getAddress();
            if (ip.length == 4 && addr.getPrefixLength() == 24 && ip[0] == 10 && ip[1] == 77 &&
                    ip[2] == 42 && ip[3] >= 20 && ip[3] <= 60) return true;
        }
        return false;
    }

    @Override public void onLinkPropertiesChanged(Network network, LinkProperties properties) {
        // Wait for the car DHCP lease. onAvailable can arrive before the address.
        if (hasCarAddress(properties)) use(network);
    }

    void use(Network network) {
        if (listener == null || setup.network != null || network == null) return;
        setup.network = network;
        listener.ready();
    }

    @Override public void onUnavailable() {
        if (listener != null) listener.failed();
    }

    @Override public void onLost(Network network) {
        if (listener != null && network.equals(setup.network)) listener.failed();
    }

    void release() {
        listener = null;
        try { manager.unregisterNetworkCallback(this); }
        catch (IllegalArgumentException | SecurityException ignored) {}
    }
}
