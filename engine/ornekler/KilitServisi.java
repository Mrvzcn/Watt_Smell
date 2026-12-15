package com.ornek.enerji;

import android.content.Context;
import android.os.PowerManager;

public class KilitServisi {
    private PowerManager.WakeLock wakeLock;

    public void baslat(Context context) {
        PowerManager pm = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:kilit");
        wakeLock.acquire();
        isYap();
        // release() unutuldu: enerji kokusu
    }

    private void isYap() {
        System.out.println("çalışıyor");
    }
}
