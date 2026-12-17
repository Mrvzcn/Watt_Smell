// KOKULU 2: private alan dinleyici; onCreate'te kaydediliyor, kaldırılmıyor.
// Beklenen: SensorListenerNotUnregistered, high, confirmed, satır 17–18
import android.app.Activity;
import android.hardware.*;
import android.os.Bundle;

public class KS2_AlanDinleyici extends Activity {
    private SensorManager sm;
    private final SensorEventListener dinleyici = new SensorEventListener() {
        public void onSensorChanged(SensorEvent e) { }
        public void onAccuracyChanged(Sensor s, int a) { }
    };

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        Sensor jiro = sm.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
        sm.registerListener(dinleyici, jiro,
                SensorManager.SENSOR_DELAY_FASTEST);
    }
}
