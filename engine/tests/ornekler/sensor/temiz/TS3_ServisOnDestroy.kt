// TEMİZ 3: Servis; onStartCommand'da kaydedilip onDestroy'da kaldırılıyor (Merve'nin clean kalıbı).
import android.app.Service
import android.content.Intent
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.IBinder

class TS3_ServisOnDestroy : Service(), SensorEventListener {
    private lateinit var sensorManager: SensorManager

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val ivme = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        sensorManager.registerListener(this, ivme, SensorManager.SENSOR_DELAY_FASTEST)
        return START_STICKY
    }

    override fun onDestroy() {
        sensorManager.unregisterListener(this)
        super.onDestroy()
    }

    override fun onSensorChanged(event: SensorEvent?) {}
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}
    override fun onBind(intent: Intent?): IBinder? = null
}
