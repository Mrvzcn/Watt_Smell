// KOKULU 5: Zaman aşımıyla alınıyor ama hiç bırakılmıyor. 10 dakika boyunca telefon uyuyamaz.
// Beklenen: WakeLockNotReleased, low, confirmed, satır 10
import android.os.PowerManager;

public class K5_ZamanAsimliBirakilmiyor {
    private PowerManager.WakeLock kilit;

    void baslat(PowerManager pm) {
        kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:k5");
        kilit.acquire(10 * 60 * 1000L);
        isYap();
    }

    void isYap() { }
}
