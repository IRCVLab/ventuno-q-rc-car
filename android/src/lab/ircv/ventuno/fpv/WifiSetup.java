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

    WifiSetup(String host, String key) {
        this.host = host;
        this.key = key;
    }

    static WifiSetup request(InputStream input, OutputStream output) throws IOException {
        output.write(new byte[]{'W', '0', '1'});
        output.flush();
        DataInputStream in = new DataInputStream(input);
        if (in.readUnsignedByte() != 'W' || in.readInt() != 68) {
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
        return new WifiSetup(host.getHostAddress(), key);
    }
}
