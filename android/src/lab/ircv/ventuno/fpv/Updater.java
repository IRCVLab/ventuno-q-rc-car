package lab.ircv.ventuno.fpv;

import android.app.AlertDialog;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.net.ssl.HttpsURLConnection;

final class Updater {
    private static final String REPO = "IRCVLab/ventuno-q-rc-car";
    private static final String RELEASES = "https://api.github.com/repos/" + REPO + "/releases?per_page=30";
    private static final Pattern TAG = Pattern.compile("(?:rc|fpv)-v[0-9]+\\.[0-9]+\\.[0-9]+");
    private static final Pattern APK = Pattern.compile("VENTUNO-FPV-([0-9]{1,9})\\.apk");
    private static final int MAX_APK = 4 * 1024 * 1024;
    private static final AtomicBoolean CHECKING = new AtomicBoolean();
    static volatile boolean installing;

    private static final class Release {
        final long version;
        final String url;
        final String digest;

        Release(long version, String url, String digest) {
            this.version = version;
            this.url = url;
            this.digest = digest;
        }
    }

    static String version(Context context) {
        try {
            return context.getPackageManager().getPackageInfo(context.getPackageName(), 0).versionName;
        } catch (PackageManager.NameNotFoundException exception) {
            return "";
        }
    }

    static void openInstallPermission(Context context) {
        Intent intent = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:" + context.getPackageName()));
        context.startActivity(intent);
    }

    static void check(MainActivity activity, boolean manual) {
        if (!activity.canUpdate() || installing) {
            if (manual) activity.toast("차량 연결을 해제한 뒤 업데이트하세요.");
            return;
        }
        if (!CHECKING.compareAndSet(false, true)) {
            if (manual) activity.toast("업데이트를 확인하고 있습니다.");
            return;
        }
        if (manual) activity.toast("업데이트 확인 중");
        new Thread(() -> performCheck(activity, manual), "fpv-update").start();
    }

    private static void performCheck(MainActivity activity, boolean manual) {
        File file = null;
        try {
            PackageManager packages = activity.getPackageManager();
            int flags = Build.VERSION.SDK_INT >= 28 ? PackageManager.GET_SIGNING_CERTIFICATES : PackageManager.GET_SIGNATURES;
            PackageInfo installed = packages.getPackageInfo(activity.getPackageName(), flags);
            Release update = newest(code(installed));
            activity.preferences().edit().putLong("checkedAt", System.currentTimeMillis()).apply();
            if (update == null) {
                if (manual) activity.runOnUiThread(() -> activity.toast("최신 버전입니다."));
                return;
            }
            if (!packages.canRequestPackageInstalls()) {
                activity.runOnUiThread(() -> {
                    if (!activity.canUpdate()) return;
                    if (manual) {
                        new AlertDialog.Builder(activity).setTitle("업데이트 설치 허용")
                                .setMessage("Android 설정에서 VENTUNO FPV의 앱 설치를 허용한 뒤 다시 확인하세요.")
                                .setPositiveButton("Android 설정", (dialog, button) -> openInstallPermission(activity))
                                .setNegativeButton("나중에", null).show();
                    } else {
                        activity.toast("새 버전이 있습니다. 앱 설정에서 업데이트 설치를 허용하세요.");
                    }
                });
                return;
            }
            file = File.createTempFile("fpv-update-", ".apk", activity.getCacheDir());
            MessageDigest sha = MessageDigest.getInstance("SHA-256");
            try (InputStream input = open(update.url); OutputStream output = new FileOutputStream(file)) {
                copy(input, output, MAX_APK, sha);
            }
            if (!update.digest.equals("sha256:" + hex(sha.digest()))) {
                throw new SecurityException("APK digest mismatch");
            }
            PackageInfo candidate = packages.getPackageArchiveInfo(file.getAbsolutePath(), flags);
            if (candidate == null || !installed.packageName.equals(candidate.packageName) ||
                    code(candidate) != update.version || !sameSigner(installed, candidate)) {
                throw new SecurityException("APK signer, package, or version mismatch");
            }
            File ready = file;
            activity.runOnUiThread(() -> {
                if (activity.canUpdate() && !installing) {
                    installing = true;
                    new Thread(() -> commit(activity, ready), "fpv-install").start();
                } else {
                    ready.delete();
                }
            });
            file = null;
        } catch (Exception exception) {
            android.util.Log.w("VentunoFPV", "Update check failed", exception);
            if (manual) activity.runOnUiThread(() -> activity.toast("업데이트를 확인하지 못했습니다."));
        } finally {
            if (file != null) file.delete();
            CHECKING.set(false);
        }
    }

    private static Release newest(long installed) throws Exception {
        ByteArrayOutputStream metadata = new ByteArrayOutputStream();
        try (InputStream input = open(RELEASES)) {
            copy(input, metadata, 4 * 1024 * 1024, null);
        }
        JSONArray releases = new JSONArray(new String(metadata.toByteArray(), StandardCharsets.UTF_8));
        Release best = null;
        for (int index = 0; index < releases.length(); index++) {
            JSONObject release = releases.getJSONObject(index);
            String tag = release.optString("tag_name");
            if (release.optBoolean("draft") || release.optBoolean("prerelease") || !TAG.matcher(tag).matches()) continue;
            JSONArray assets = release.getJSONArray("assets");
            for (int assetIndex = 0; assetIndex < assets.length(); assetIndex++) {
                JSONObject asset = assets.getJSONObject(assetIndex);
                String name = asset.optString("name");
                Matcher match = APK.matcher(name);
                if (!match.matches() || asset.optInt("size") <= 0 || asset.optInt("size") > MAX_APK) continue;
                long code = Long.parseLong(match.group(1));
                String url = "https://github.com/" + REPO + "/releases/download/" + tag + "/" + name;
                String digest = asset.optString("digest");
                if (!url.equals(asset.optString("browser_download_url")) ||
                        !digest.matches("sha256:[a-f0-9]{64}") || code <= installed ||
                        (best != null && code <= best.version)) continue;
                best = new Release(code, url, digest);
            }
        }
        return best;
    }

    private static InputStream open(String url) throws Exception {
        HttpsURLConnection connection = (HttpsURLConnection) new URL(url).openConnection();
        connection.setConnectTimeout(8000);
        connection.setReadTimeout(10000);
        connection.setRequestProperty("User-Agent", "VENTUNO-FPV");
        try {
            if (connection.getResponseCode() != 200) throw new java.io.IOException("HTTP " + connection.getResponseCode());
            return new java.io.FilterInputStream(connection.getInputStream()) {
                @Override public void close() throws java.io.IOException {
                    try { super.close(); } finally { connection.disconnect(); }
                }
            };
        } catch (Exception exception) {
            connection.disconnect();
            throw exception;
        }
    }

    private static void copy(InputStream input, OutputStream output, int max, MessageDigest digest)
            throws java.io.IOException {
        byte[] buffer = new byte[8192];
        int total = 0;
        int read;
        while ((read = input.read(buffer)) != -1) {
            total += read;
            if (total > max) throw new java.io.IOException("Response exceeded size limit");
            if (digest != null) digest.update(buffer, 0, read);
            output.write(buffer, 0, read);
        }
    }

    private static String hex(byte[] data) {
        StringBuilder result = new StringBuilder(data.length * 2);
        for (byte item : data) result.append(String.format(Locale.ROOT, "%02x", item & 255));
        return result.toString();
    }

    private static long code(PackageInfo info) {
        return Build.VERSION.SDK_INT >= 28 ? info.getLongVersionCode() : info.versionCode;
    }

    private static boolean sameSigner(PackageInfo left, PackageInfo right) {
        Signature[] a = Build.VERSION.SDK_INT >= 28 && left.signingInfo != null ?
                left.signingInfo.getApkContentsSigners() : left.signatures;
        Signature[] b = Build.VERSION.SDK_INT >= 28 && right.signingInfo != null ?
                right.signingInfo.getApkContentsSigners() : right.signatures;
        return a != null && b != null && a.length == 1 && Arrays.equals(a, b);
    }

    private static void commit(MainActivity activity, File file) {
        PackageInstaller installer = activity.getPackageManager().getPackageInstaller();
        int id = -1;
        boolean committed = false;
        try {
            PackageInstaller.SessionParams params = new PackageInstaller.SessionParams(
                    PackageInstaller.SessionParams.MODE_FULL_INSTALL);
            params.setAppPackageName(activity.getPackageName());
            params.setSize(file.length());
            if (Build.VERSION.SDK_INT >= 31) {
                params.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
            }
            id = installer.createSession(params);
            try (PackageInstaller.Session session = installer.openSession(id)) {
                try (InputStream source = Files.newInputStream(file.toPath());
                     OutputStream target = session.openWrite("base.apk", 0, file.length())) {
                    copy(source, target, MAX_APK, null);
                    session.fsync(target);
                }
                Intent status = new Intent(activity, UpdateReceiver.class);
                int flags = PendingIntent.FLAG_UPDATE_CURRENT;
                if (Build.VERSION.SDK_INT >= 31) flags |= PendingIntent.FLAG_MUTABLE;
                PendingIntent callback = PendingIntent.getBroadcast(activity, id, status, flags);
                session.commit(callback.getIntentSender());
                committed = true;
            }
        } catch (Exception exception) {
            android.util.Log.w("VentunoFPV", "Update install failed", exception);
            activity.runOnUiThread(() -> activity.toast("업데이트 설치에 실패했습니다."));
        } finally {
            file.delete();
            if (!committed) {
                installing = false;
                if (id != -1) try { installer.abandonSession(id); } catch (IllegalStateException ignored) {}
            }
        }
    }
}
