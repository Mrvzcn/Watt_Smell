// TEMİZ 1: onResume'da açılıp onPause'da kapatılıyor.
import android.app.Activity
import android.location.LocationListener
import android.location.LocationManager

class TL1_YasamDongusu : Activity() {
    private lateinit var lm: LocationManager
    private val dinleyici = LocationListener { }

    override fun onResume() {
        super.onResume()
        lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, dinleyici)
    }

    override fun onPause() {
        lm.removeUpdates(dinleyici)
        super.onPause()
    }
}
