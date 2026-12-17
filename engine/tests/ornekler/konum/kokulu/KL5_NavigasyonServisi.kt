// KOKULU 5: Navigasyon servisi; sürekli konum bilinçli olabilir ama yine de kapatılmıyor.
// Beklenen: LocationUpdatesNotRemoved, medium, suspicious, satır 14
import android.app.Service
import android.content.Intent
import android.os.IBinder
import android.os.Looper
import com.google.android.gms.location.*

class KL5_NavigasyonServisi : Service() {
    private lateinit var client: FusedLocationProviderClient
    private val callback = object : LocationCallback() {}

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        client.requestLocationUpdates(LocationRequest.Builder(1000L).build(), callback, Looper.getMainLooper())
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
