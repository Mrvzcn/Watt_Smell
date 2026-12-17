// TEMİZ 2: Fused API; onStart'ta açılıp onStop'ta removeLocationUpdates ile kapatılıyor.
import android.app.Activity;
import android.os.Looper;
import com.google.android.gms.location.*;

public class TL2_FusedKapatiliyor extends Activity {
    private FusedLocationProviderClient client;
    private LocationRequest request;
    private final LocationCallback callback = new LocationCallback() { };

    @Override protected void onStart() {
        super.onStart();
        client.requestLocationUpdates(request, callback, Looper.getMainLooper());
    }

    @Override protected void onStop() {
        client.removeLocationUpdates(callback);
        super.onStop();
    }
}
