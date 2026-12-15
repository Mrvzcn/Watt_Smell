// TEMİZ 2: Kotlin'de try/finally.
import android.os.PowerManager

class T2_Finally(private val pm: PowerManager) {
    fun yedekle() {
        val kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:t2")
        kilit.acquire()
        try {
            dosyalariKopyala()
        } finally {
            if (kilit.isHeld) kilit.release()
        }
    }

    private fun dosyalariKopyala() {}
}
