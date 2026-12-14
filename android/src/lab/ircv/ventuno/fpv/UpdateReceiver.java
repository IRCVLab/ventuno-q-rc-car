package lab.ircv.ventuno.fpv;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;

public final class UpdateReceiver extends BroadcastReceiver {
    private static Intent approval;

    static Intent takeApproval() {
        Intent next = approval;
        approval = null;
        return next;
    }

    @Override public void onReceive(Context context, Intent result) {
        int status = result.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        MainActivity activity = MainActivity.visible;
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            approval = result.getParcelableExtra(Intent.EXTRA_INTENT);
            if (activity != null) activity.handleInstallConfirmation();
            return;
        }
        Updater.installing = false;
        if (status != PackageInstaller.STATUS_SUCCESS && activity != null) {
            activity.toast("업데이트 설치를 완료하지 못했습니다.");
        }
    }
}
