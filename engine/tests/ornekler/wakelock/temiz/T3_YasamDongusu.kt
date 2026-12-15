// TEMİZ 3: onResume'da alınıp onPause'da bırakılıyor. Farklı metotlar ama doğru kullanım.
import android.app.Activity
import android.os.PowerManager

class T3_YasamDongusu : Activity() {
    private var wakeLock: PowerManager.WakeLock? = null

    override fun onResume() {
        super.onResume()
        wakeLock = (getSystemService(POWER_SERVICE) as PowerManager).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:t3")
        wakeLock?.acquire()
    }

    override fun onPause() {
        wakeLock?.release()
        super.onPause()
    }
}
