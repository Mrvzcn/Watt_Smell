// KOKULU 1: Yerel değişken; kilit alınıyor, hiç bırakılmıyor.
// Beklenen: WakeLockNotReleased, high, confirmed, satır 11
import android.content.Context;
import android.os.PowerManager;

public class K1_HicBirakilmiyor {
    void senkronla(Context context) {
        PowerManager pm = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
        PowerManager.WakeLock kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:k1");

        kilit.acquire();
        veriyiIndir();
    }

    void veriyiIndir() { }
}
