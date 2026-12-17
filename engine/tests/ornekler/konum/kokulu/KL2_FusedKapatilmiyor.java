// KOKULU 2: FusedLocationProviderClient; onStart'ta açılıyor, hiçbir yerde kapatılmıyor.
// Beklenen: LocationUpdatesNotRemoved, high, confirmed, satır 16
import android.app.Activity;
import android.os.Looper;
import com.google.android.gms.location.FusedLocationProviderClient;
import com.google.android.gms.location.LocationCallback;
import com.google.android.gms.location.LocationRequest;

public class KL2_FusedKapatilmiyor extends Activity {
    private FusedLocationProviderClient client;
    private LocationRequest request;
    private final LocationCallback callback = new LocationCallback() { };

    @Override protected void onStart() {
        super.onStart();
        client.requestLocationUpdates(request, callback, Looper.getMainLooper());
    }
}
