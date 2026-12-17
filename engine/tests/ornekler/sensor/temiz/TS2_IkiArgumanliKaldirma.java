// TEMİZ 2: unregisterListener(dinleyici, sensor) — iki argümanlı kaldırma da sayılmalı.
import android.hardware.*;

public class TS2_IkiArgumanliKaldirma {
    private SensorManager sm;
    private Sensor isik;
    private final SensorEventListener dinleyici = new SensorEventListener() {
        public void onSensorChanged(SensorEvent e) { }
        public void onAccuracyChanged(Sensor s, int a) { }
    };

    void baslat() { sm.registerListener(dinleyici, isik, SensorManager.SENSOR_DELAY_NORMAL); }
    void durdur() { sm.unregisterListener(dinleyici, isik); }
}
