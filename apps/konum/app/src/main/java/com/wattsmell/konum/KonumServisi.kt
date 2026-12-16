package com.wattsmell.konum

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
 * kapatabiliyor. Uygulama kapanırsa konum isteği de onunla birlikte biter ve
 * ölçümde fark görünmez. Servis, iki sürümde de uygulamayı aynı şekilde açık
 * tutar; böylece aradaki tek fark KonumTakibi içindeki removeUpdates() satırı olur.
 */
class KonumServisi : Service() {

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        bildirimiGoster()
        // Konum güncellemeleri ana iş parçacığının Looper'ına gelir; ekranı dondurmaz,
        // çünkü her güncelleme çok kısa bir iş.
        KonumTakibi.baslat(this)
        return START_NOT_STICKY
    }

    private fun bildirimiGoster() {
        val kanalId = "konum"
        val yonetici = getSystemService(NotificationManager::class.java)
        yonetici.createNotificationChannel(
            NotificationChannel(kanalId, "Konum takibi", NotificationManager.IMPORTANCE_LOW)
        )
        val bildirim = NotificationCompat.Builder(this, kanalId)
            .setContentTitle("WattSmell Konum")
            .setContentText("Servis çalışıyor")
            .setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setOngoing(true)
            .build()

        val tur = if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION else 0
        ServiceCompat.startForeground(this, 1, bildirim, tur)
    }
}
