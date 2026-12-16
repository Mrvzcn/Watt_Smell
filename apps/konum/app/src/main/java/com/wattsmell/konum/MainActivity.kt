package com.wattsmell.konum

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

/**
 * Tek ekranlı basit arayüz. İki sürümde de AYNI.
 * Merve'nin UI Automator senaryosu (Görev 16) düğmeleri yazılarından bulacak:
 * "Konum takibini başlat" ve "Durdur".
 */
class MainActivity : AppCompatActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Konum izni çalışma anında istenir (manifestte yazmak yetmez).
        // Android 13 ve üstünde ön plan servisinin bildirimi için bildirim izni de gerekir.
        izinleriIste()

        val surum = TextView(this).apply {
            text = "Paket: $packageName"
            textSize = 16f
        }

        val baslat = Button(this).apply {
            text = "Konum takibini başlat"
            setOnClickListener {
                if (konumIzniVar()) {
                    ContextCompat.startForegroundService(
                        this@MainActivity,
                        Intent(this@MainActivity, KonumServisi::class.java)
                    )
                } else {
                    // İzin yokken konum türündeki ön plan servisi başlatılamaz (uygulama çöker).
                    Toast.makeText(this@MainActivity, "Önce konum iznini verin", Toast.LENGTH_SHORT).show()
                    izinleriIste()
                }
            }
        }

        val durdur = Button(this).apply {
            text = "Durdur"
            setOnClickListener {
                stopService(Intent(this@MainActivity, KonumServisi::class.java))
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

    private fun konumIzniVar(): Boolean =
        ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED

    private fun izinleriIste() {
        val izinler = mutableListOf(
            Manifest.permission.ACCESS_FINE_LOCATION,
            Manifest.permission.ACCESS_COARSE_LOCATION,
        )
        if (Build.VERSION.SDK_INT >= 33) {
            izinler += Manifest.permission.POST_NOTIFICATIONS
        }
        requestPermissions(izinler.toTypedArray(), 0)
    }
}
