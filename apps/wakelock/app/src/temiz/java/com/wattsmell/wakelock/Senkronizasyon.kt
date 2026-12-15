package com.wattsmell.wakelock

import android.content.Context
import android.os.PowerManager

/**
 * TEMİZ SÜRÜM
 * Kilit alınıyor, iş yapılıyor ve iş bitince kilit bırakılıyor.
 * finally bloğu sayesinde iş sırasında hata çıksa bile kilit bırakılır.
 */
object Senkronizasyon {

    // Kokulu sürümle aynı yapı; tek fark aşağıdaki release() satırı.
    private var kilit: PowerManager.WakeLock? = null

    fun calistir(context: Context) {
        val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
        kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "WattSmell:senkron")
        kilit?.acquire()

        try {
            veriyiIsle()
        } finally {
            kilit?.release()
        }
    }

    // Gerçek bir senkronizasyonun yerine 10 saniye bekliyoruz.
    private fun veriyiIsle() {
        Thread.sleep(10_000)
    }
}
