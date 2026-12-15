// KOKULU 3: release() var ama finally içinde değil. indir() hata verirse kilit açık kalır.
// Beklenen: WakeLockNotReleasedOnError, medium, satır 11–13
import android.os.PowerManager;

public class K3_FinallyYok {
    private PowerManager.WakeLock lock;

    void calis(PowerManager pm, String url) {
        lock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:k3");

        lock.acquire();
        indir(url);
        lock.release();
    }

    void indir(String url) { }
}
