// TEMİZ 5: acquire() ve release() arasında hiçbir iş yok; hata çıkacak bir şey yok.
import android.os.PowerManager;

public class T5_ArkaArkaya {
    void dene(PowerManager pm) {
        PowerManager.WakeLock kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:t5");
        kilit.acquire();
        kilit.release();
    }
}
