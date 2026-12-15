// KOKULU 4: Kotlin'de aynı durum: release() finally dışında.
// Beklenen: WakeLockNotReleasedOnError, medium, satır 9–12
import android.os.PowerManager

class K4_FinallyYok(private val pm: PowerManager) {
    fun yedekle() {
        val kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:k4")

        kilit.acquire()
        dosyalariKopyala()
        sunucuyaGonder()
        kilit.release()
    }

    private fun dosyalariKopyala() {}
    private fun sunucuyaGonder() {}
}
