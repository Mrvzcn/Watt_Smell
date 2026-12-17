// KOKULU 1: Activity kendisi dinleyici; onResume'da kaydediliyor, hiç kaldırılmıyor.
// Beklenen: SensorListenerNotUnregistered, high, confirmed, satır 15
import android.app.Activity
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager

class KS1_HicKaldirilmiyor : Activity(), SensorEventListener {
    private lateinit var sensorManager: SensorManager

    override fun onResume() {
        super.onResume()
        val ivme = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        sensorManager.registerListener(this, ivme, SensorManager.SENSOR_DELAY_GAME)
    }

    override fun onSensorChanged(event: SensorEvent?) {}
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}
}
