package com.wattsmell.wakelock

import android.Manifest
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

/**
 * Tek ekranlı basit arayüz. İki sürümde de AYNI.
 * Merve'nin UI Automator senaryosu (Görev 16) düğmeleri yazılarından bulacak:
 * "Senkronizasyonu başlat" ve "Durdur".
 */
class MainActivity : AppCompatActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Android 13 ve üstünde bildirim izni gerekir (ön plan servisinin bildirimi için).
        if (Build.VERSION.SDK_INT >= 33) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 0)
        }

        val surum = TextView(this).apply {
            text = "Paket: $packageName"
            textSize = 16f
        }

        val baslat = Button(this).apply {
            text = "Senkronizasyonu başlat"
            setOnClickListener {
                ContextCompat.startForegroundService(
                    this@MainActivity,
                    Intent(this@MainActivity, SenkronServisi::class.java)
                )
            }
        }

        val durdur = Button(this).apply {
            text = "Durdur"
            setOnClickListener {
                stopService(Intent(this@MainActivity, SenkronServisi::class.java))
            }
        }

        val duzen = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 200, 48, 48)
            addView(surum)
            addView(baslat)
            addView(durdur)
        }
        setContentView(duzen)
    }
}
