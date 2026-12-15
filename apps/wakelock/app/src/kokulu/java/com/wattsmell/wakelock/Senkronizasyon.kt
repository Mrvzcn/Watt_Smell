package com.wattsmell.wakelock

import android.content.Context
import android.os.PowerManager

/**
 * KOKULU SÜRÜM
 * Kilit alınıyor, iş yapılıyor, ama kilit hiç bırakılmıyor.
 * Telefon ekran kapalıyken de uyuyamaz ve pil boşa harcanır.
 */
object Senkronizasyon {

    // Kilit burada tutulur; böylece çöp toplayıcı onu silemez ve açık kalır.
    private var kilit: PowerManager.WakeLock? = null

    fun calistir(context: Context) {
        val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
        kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "WattSmell:senkron")
        kilit?.acquire()

        veriyiIsle()

        // ENERJİ KOKUSU: release() çağrılmıyor. İş bitti ama kilit açık kaldı.
    }

    // Gerçek bir senkronizasyonun yerine 10 saniye bekliyoruz.
    private fun veriyiIsle() {
        Thread.sleep(10_000)
    }
}
