// KOKULU 2: private alan; onCreate'te alınıyor, sınıfın hiçbir yerinde bırakılmıyor.
// Beklenen: WakeLockNotReleased, high, confirmed, satır 13
import android.app.Activity
import android.os.Bundle
import android.os.PowerManager

class K2_AlanHicBirakilmiyor : Activity() {
    private lateinit var wakeLock: PowerManager.WakeLock

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        wakeLock = (getSystemService(POWER_SERVICE) as PowerManager).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:k2")
        wakeLock.acquire()
    }
}
