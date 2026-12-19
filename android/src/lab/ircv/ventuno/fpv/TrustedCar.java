package lab.ircv.ventuno.fpv;

import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

// Reuse only a previously authenticated car. Neither its subnet nor its name proves identity.
final class TrustedCar {
    private static final String ALIAS = "ventuno.direct.v1";
    private static final String RECORD = "trustedDirect";
    private static final String AES = "AES/GCM/NoPadding";

    private static SecretKey key(boolean create) throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if (store.containsAlias(ALIAS)) return (SecretKey) store.getKey(ALIAS, null);
        if (!create) return null;
        KeyGenerator gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        gen.init(new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
        return gen.generateKey();
    }

    static synchronized void save(SharedPreferences prefs, String address, WifiSetup setup) {
        if (address == null || setup.ssid == null) return;
        try {
            Cipher cipher = Cipher.getInstance(AES);
            cipher.init(Cipher.ENCRYPT_MODE, key(true));
            cipher.updateAAD(address.getBytes(StandardCharsets.US_ASCII));
            String radio = setup.bssid == null ? "" : setup.bssid;
            byte[] data = cipher.doFinal((setup.key + setup.ssid + radio).getBytes(StandardCharsets.US_ASCII));
            prefs.edit().putString(RECORD, Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP)
                    + "." + Base64.encodeToString(data, Base64.NO_WRAP)).apply();
        } catch (Exception ignored) {
            // KeyStore may be unavailable. The normal paired setup remains available.
        }
    }

    static synchronized WifiSetup load(SharedPreferences prefs, String address) {
        if (address.isEmpty() || !prefs.contains(RECORD)) return null;
        try {
            String[] parts = prefs.getString(RECORD, "").split("[.]");
            Cipher cipher = Cipher.getInstance(AES);
            cipher.init(Cipher.DECRYPT_MODE, key(false),
                    new GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)));
            cipher.updateAAD(address.getBytes(StandardCharsets.US_ASCII));
            String value = new String(cipher.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)),
                    StandardCharsets.US_ASCII);
            if (!value.matches("[A-Za-z0-9_-]{64}VENTUNO-Q-[0-9A-F]{6}(02(:[0-9a-f]{2}){5})?")) return null;
            WifiSetup car = new WifiSetup("10.77.42.1", value.substring(0, 64));
            // 1.0.8 recorded only the exact SSID. Its TLS pin remains authoritative.
            car.ssid = value.substring(64, 80);
            if (value.length() == 97) car.bssid = value.substring(80);
            return car;
        } catch (Exception ignored) {
            return null;
        }
    }
}
