package lab.ircv.ventuno.fpv;

import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;

final class WifiSetup {
    final String host;
    final String key;
    android.net.Network network;
    String ssid, bssid;

    WifiSetup(String host, String key) {
        this.host = host;
        this.key = key;
    }

    static WifiSetup request(InputStream input, OutputStream output) throws IOException {
        return request(input, output, false);
    }

    static WifiSetup request(InputStream input, OutputStream output, boolean direct) throws IOException {
        output.write(new byte[]{'W', '0', (byte) (direct ? '2' : '1')});
        output.flush();
        DataInputStream in = new DataInputStream(input);
        if (in.readUnsignedByte() != 'W' || in.readInt() != (direct ? 101 : 68)) {
            throw new IOException("Unsupported Wi-Fi pairing");
        }
        byte[] encoded = new byte[64];
        byte[] address = new byte[4];
        in.readFully(encoded);
        in.readFully(address);
        String key = new String(encoded, StandardCharsets.US_ASCII);
        InetAddress host = InetAddress.getByAddress(address);
        if (!key.matches("[A-Za-z0-9_-]{64}") || host.isAnyLocalAddress() ||
                host.isLoopbackAddress() || host.isMulticastAddress()) {
            throw new IOException("Invalid vehicle response");
        }
        WifiSetup result = new WifiSetup(host.getHostAddress(), key);
        if (direct) {
            byte[] ssid = new byte[16], bssid = new byte[17];
            in.readFully(ssid);
            in.readFully(bssid);
            result.ssid = new String(ssid, StandardCharsets.US_ASCII);
            result.bssid = new String(bssid, StandardCharsets.US_ASCII);
            if (!"10.77.42.1".equals(result.host) || !result.ssid.matches("VENTUNO-Q-[0-9A-F]{6}") ||
                    !result.bssid.matches("02(:[0-9a-f]{2}){5}"))
                throw new IOException("Invalid direct AP");
        }
        return result;
    }
}
