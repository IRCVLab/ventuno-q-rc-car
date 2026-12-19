package lab.ircv.ventuno.fpv;

import android.net.ConnectivityManager;
import android.net.MacAddress;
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
            WifiNetworkSpecifier ap = new WifiNetworkSpecifier.Builder()
                    .setSsid(setup.ssid).setBssid(MacAddress.fromString(setup.bssid)).build();
            NetworkRequest request = new NetworkRequest.Builder()
                    .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                    .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    .setNetworkSpecifier(ap).build();
            manager.requestNetwork(request, this, ui, 45000);
        } catch (RuntimeException e) {
            target.failed();
        }
    }

    @Override public void onAvailable(Network network) {
        if (listener == null || setup.network != null) return;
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
