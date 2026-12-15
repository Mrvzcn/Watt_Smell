// TEMİZ 4: WakeLock değil, Semaphore.acquire(). Motor bunu karıştırmamalı.
import java.util.concurrent.Semaphore;

public class T4_BaskaAcquire {
    private final Semaphore izin = new Semaphore(1);

    void calis() throws InterruptedException {
        izin.acquire();
        islemYap();
    }

    void islemYap() { }
}
