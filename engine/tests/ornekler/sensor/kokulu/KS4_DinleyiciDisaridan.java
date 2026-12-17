// KOKULU 4: Dinleyici dışarıdan geliyor; kaldırma başka sınıfta olabilir.
// Beklenen: SensorListenerNotUnregistered, medium, suspicious, satır 11
import android.hardware.Sensor;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;

public class KS4_DinleyiciDisaridan {
    private SensorManager sm;

    public void baslat(SensorEventListener dinleyici, Sensor sensor) {
        sm.registerListener(dinleyici, sensor, SensorManager.SENSOR_DELAY_NORMAL);
    }
}
