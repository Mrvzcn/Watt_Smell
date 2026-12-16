package com.wattsmell.konum

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Looper
import android.util.Log
import androidx.core.content.ContextCompat

/**
 * KOKULU SÜRÜM
 * GPS'ten saniyede bir konum isteniyor, ama istek hiç kapatılmıyor.
 * İş bittikten sonra da GPS açık kalır; ekran kapalıyken bile pil boşa harcanır.
 */
object KonumTakibi {

    private const val ETIKET = "KonumTakibi"

    // Dinleyici burada tutulur; böylece çöp toplayıcı onu silemez ve istek açık kalır.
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

        // ENERJİ KOKUSU: removeUpdates() hiçbir yerde çağrılmıyor. Temiz sürüm 30 saniye
        // sonra isteği kapatıyor; burada ise GPS servis durdurulsa bile açık kalıyor.
    }
}
