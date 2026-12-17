// TEMİZ 1: onResume'da kaydedilip onPause'da kaldırılıyor.
import android.app.Activity
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager

class TS1_YasamDongusu : Activity(), SensorEventListener {
    private lateinit var sensorManager: SensorManager

    override fun onResume() {
        super.onResume()
        val ivme = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        sensorManager.registerListener(this, ivme, SensorManager.SENSOR_DELAY_GAME)
    }

    override fun onPause() {
        sensorManager.unregisterListener(this)
        super.onPause()
    }

    override fun onSensorChanged(event: SensorEvent?) {}
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}
}
