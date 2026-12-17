// TEMİZ 5: 10 saniyelik ölçüm; Handler ile kaldırılıyor.
import android.hardware.Sensor
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Handler
import android.os.Looper

class TS5_SureliKaldirma(private val sm: SensorManager, private val dinleyici: SensorEventListener) {
    fun olc() {
        val ivme = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        sm.registerListener(dinleyici, ivme, SensorManager.SENSOR_DELAY_GAME)
        Handler(Looper.getMainLooper()).postDelayed({ sm.unregisterListener(dinleyici) }, 10_000L)
    }
}
