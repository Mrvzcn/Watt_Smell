// TEMİZ 1: release() finally içinde. Hata olsa bile kilit bırakılır.
import android.os.PowerManager;

public class T1_Finally {
    void senkronla(PowerManager pm) {
        PowerManager.WakeLock kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:t1");
        kilit.acquire();
        try {
            veriyiIndir();
        } finally {
            kilit.release();
        }
    }

    void veriyiIndir() { }
}
