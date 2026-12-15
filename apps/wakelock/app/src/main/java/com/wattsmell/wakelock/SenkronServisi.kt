package com.wattsmell.wakelock

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat

/**
 * Ön plan servisi. İki sürümde de AYNI.
 *
 * Neden ön plan servisi? Yeni Android sürümleri arka plandaki uygulamaları
 * kapatabiliyor. Uygulama kapanırsa sistem kilidi kendisi bırakır ve ölçümde
 * fark görünmez. Servis, iki sürümde de uygulamayı aynı şekilde açık tutar;
 * böylece aradaki tek fark release() satırı olur.
 */
class SenkronServisi : Service() {

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        bildirimiGoster()
        // Asıl iş ayrı bir iş parçacığında yapılır, ekran donmasın diye.
        Thread { Senkronizasyon.calistir(this) }.start()
        return START_NOT_STICKY
    }

    private fun bildirimiGoster() {
        val kanalId = "senkron"
        val yonetici = getSystemService(NotificationManager::class.java)
        yonetici.createNotificationChannel(
            NotificationChannel(kanalId, "Senkronizasyon", NotificationManager.IMPORTANCE_LOW)
        )
        val bildirim = NotificationCompat.Builder(this, kanalId)
            .setContentTitle("WattSmell WakeLock")
            .setContentText("Servis çalışıyor")
            .setSmallIcon(android.R.drawable.ic_popup_sync)
            .setOngoing(true)
            .build()

        val tur = if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC else 0
        ServiceCompat.startForeground(this, 1, bildirim, tur)
    }
}
