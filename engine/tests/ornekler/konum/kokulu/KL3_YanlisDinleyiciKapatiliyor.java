// KOKULU 3: removeUpdates var ama BAŞKA bir dinleyici için. Açılan dinleyici hiç kapatılmıyor.
// Beklenen: LocationUpdatesNotRemoved, high, confirmed, satır 13
import android.location.LocationListener;
import android.location.LocationManager;

public class KL3_YanlisDinleyiciKapatiliyor {
    private LocationManager lm;
    private LocationListener eskiDinleyici;
    private LocationListener yeniDinleyici;

    void yenile() {
        lm.removeUpdates(eskiDinleyici);
        lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, yeniDinleyici);
    }
}
