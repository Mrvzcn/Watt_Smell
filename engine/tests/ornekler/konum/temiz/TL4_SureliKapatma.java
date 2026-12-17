// TEMİZ 4: 30 saniye sonra Handler ile kapatılıyor (Ayşe'nin temiz sürümündeki kalıp).
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Handler;
import android.os.Looper;

public class TL4_SureliKapatma {
    private LocationManager lm;
    private final LocationListener dinleyici = konum -> { };

    void baslat() {
        lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, dinleyici);
        new Handler(Looper.getMainLooper()).postDelayed(() -> lm.removeUpdates(dinleyici), 30_000L);
    }
}
