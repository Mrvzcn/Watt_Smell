// KOKULU 5: Adım sayar sensörü; arka planda çalışması bilinçli olabilir ama kaldırılmıyor.
// Beklenen: SensorListenerNotUnregistered, medium, suspicious, satır 12
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager

class KS5_AdimSayar(private val sm: SensorManager) : SensorEventListener {
    fun baslat() {
        val adim = sm.getDefaultSensor(Sensor.TYPE_STEP_COUNTER)
        // Adımlar gün boyu sayılsın
        sm.registerListener(this, adim, SensorManager.SENSOR_DELAY_NORMAL)
    }

    override fun onSensorChanged(event: SensorEvent?) {}
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}
}
