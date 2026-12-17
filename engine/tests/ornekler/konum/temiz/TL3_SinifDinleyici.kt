// TEMİZ 3: Sınıfın kendisi dinleyici (this); onDestroy'da removeUpdates(this).
import android.app.Service
import android.content.Intent
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.IBinder

class TL3_SinifDinleyici : Service(), LocationListener {
    private lateinit var lm: LocationManager

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 2000L, 5f, this)
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        lm.removeUpdates(this)
        super.onDestroy()
    }

    override fun onLocationChanged(location: Location) {}
    override fun onBind(intent: Intent?): IBinder? = null
}
