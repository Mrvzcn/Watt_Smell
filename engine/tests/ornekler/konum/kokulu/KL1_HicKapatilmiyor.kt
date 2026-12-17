// KOKULU 1: LocationManager ile GPS isteniyor, hiç kapatılmıyor.
// Beklenen: LocationUpdatesNotRemoved, high, confirmed, satır 13–14
import android.content.Context
import android.location.LocationListener
import android.location.LocationManager

class KL1_HicKapatilmiyor(private val context: Context) {
    private val dinleyici = LocationListener { }

    fun baslat() {
        val lm = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
        // GPS saniyede bir
        lm.requestLocationUpdates(LocationManager.GPS_PROVIDER,
            1000L, 0f, dinleyici)
    }
}
