package com.ornek.enerji

import android.content.Context
import android.os.PowerManager

class KilitServisi {
    private var wakeLock: PowerManager.WakeLock? = null

    fun baslat(context: Context) {
        val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ornek:kilit")
        wakeLock?.acquire()
        isYap()
        wakeLock?.release()
    }

    private fun isYap() {
        println("çalışıyor")
    }
}
