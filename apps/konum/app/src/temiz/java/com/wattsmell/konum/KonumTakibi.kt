package com.wattsmell.konum

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Handler
import android.os.Looper
import android.util.Log
import androidx.core.content.ContextCompat

/**
 * TEMİZ SÜRÜM
 * GPS'ten saniyede bir konum isteniyor ve 30 saniye sonra istek kapatılıyor.
 * İş bitince GPS kapanır ve telefon ekran kapalıyken pil harcamaz.
 */
object KonumTakibi {

    private const val ETIKET = "KonumTakibi"

    // Kokulu sürümle aynı süre. Sorunlu sürümde bu süre dolunca hiçbir şey olmaz.
    private const val SURE_MS = 30_000L

    // Kokulu sürümle aynı yapı; tek fark aşağıdaki removeUpdates() satırı.
    private val dinleyici = LocationListener { konum: Location ->
        Log.d(ETIKET, "Konum geldi: ${konum.latitude}, ${konum.longitude}")
    }

    fun baslat(context: Context) {
        // İzin yoksa hiçbir şey yapma (MainActivity izni zaten istiyor).
        if (ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) !=
            PackageManager.PERMISSION_GRANTED
        ) return

        val lm = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
        lm.requestLocationUpdates(
            LocationManager.GPS_PROVIDER,
            1_000L,   // en az 1 saniyede bir
            0f,       // telefon hiç hareket etmese bile
            dinleyici,
            Looper.getMainLooper()
        )

        // 30 saniye sonra konum isteğini kapat.
        Handler(Looper.getMainLooper()).postDelayed({
            lm.removeUpdates(dinleyici)
            Log.d(ETIKET, "Konum takibi kapatıldı")
        }, SURE_MS)
    }
}
