// KOKULU 3: unregisterListener var ama BAŞKA bir dinleyici için.
// Beklenen: SensorListenerNotUnregistered, high, confirmed, satır 13
import android.hardware.Sensor
import android.hardware.SensorEventListener
import android.hardware.SensorManager

class KS3_YanlisDinleyiciKaldiriliyor(private val sm: SensorManager) {
    private lateinit var ivmeDinleyici: SensorEventListener
    private lateinit var jiroDinleyici: SensorEventListener

    fun baslat() {
        val ivme = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        sm.registerListener(ivmeDinleyici, ivme, SensorManager.SENSOR_DELAY_UI)
    }

    fun durdur() {
        sm.unregisterListener(jiroDinleyici)
    }
}
