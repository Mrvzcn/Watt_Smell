// KOKULU 4: Dinleyici dışarıdan parametre olarak geliyor; bu dosyada kapatılmıyor.
// Kapatma başka bir sınıfta olabilir.
// Beklenen: LocationUpdatesNotRemoved, medium, suspicious, satır 9
import android.location.LocationListener
import android.location.LocationManager

class KL4_DinleyiciDisaridan(private val lm: LocationManager) {
    fun baslat(dinleyici: LocationListener) {
        lm.requestLocationUpdates(LocationManager.NETWORK_PROVIDER, 5000L, 10f, dinleyici)
    }
}
