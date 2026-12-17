"""Görev 24: açık kaynak uygulamalarda görülen kalıplar için testler.

Bu örnekler gerçek uygulamalardaki kodun birebir kopyası değil, aynı kalıbı gösteren
kısa örneklerdir (bkz. docs/degerlendirme.md). Her biri motorun bir zamanlar yanlış
sonuç verdiği ya da vermesi muhtemel bir durumu korur.
"""
from engine.kurallar import TUM_KURALLAR
from engine.parser import KodDosyasi


def tara(ad: str, kod: str):
    d = KodDosyasi(ad, kaynak=kod.encode("utf-8"))
    return [b for k in TUM_KURALLAR for b in k.kontrol_et(d)]


def test_if_else_dallarinda_acquire_release_yanlis_uyari_vermez():
    """AntennaPod (stayAwake): acquire ve release ayrı if/else dallarında."""
    kod = """
import android.os.PowerManager;
class Oynatici {
    private PowerManager.WakeLock kilit;
    void hazirla(PowerManager pm) { kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "o"); }
    private void uyanikKal(boolean uyanik) {
        if (uyanik && !kilit.isHeld()) {
            kilit.acquire();
        } else if (!uyanik && kilit.isHeld()) {
            kilit.release();
        }
    }
}"""
    assert tara("Oynatici.java", kod) == []


def test_yardimci_metotla_alinan_kilit_supheli_ve_orta_onemli():
    """OpenTracks (SystemUtils.acquireWakeLock): kilit parametre olarak geliyor, başka yerde bırakılıyor."""
    kod = """
import android.os.PowerManager;
class Yardimci {
    static PowerManager.WakeLock kilitAl(PowerManager pm, PowerManager.WakeLock kilit) {
        if (kilit == null) {
            kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "y");
        }
        kilit.acquire();
        return kilit;
    }
}"""
    bulgular = tara("Yardimci.java", kod)
    assert [(b.rule_id, b.status, b.severity) for b in bulgular] == \
        [("WakeLockNotReleased", "suspicious", "medium")]


def test_sarmalayici_sinifta_farkli_adli_kapatma_supheli():
    """OpenTracks (MyTracksLocationManager): açma bir alanla, kapatma bir parametreyle yapılıyor."""
    kod = """
import android.os.Looper;
import com.google.android.gms.location.*;
class KonumYoneticisi {
    private final FusedLocationProviderClient istemci;
    private LocationCallback kayitliCallback;
    private LocationRequest istek;
    KonumYoneticisi(FusedLocationProviderClient i) { istemci = i; }
    void baslat(LocationCallback cb) {
        kayitliCallback = cb;
        istemci.requestLocationUpdates(istek, kayitliCallback, Looper.getMainLooper());
    }
    void durdur(final LocationCallback dinleyici) {
        kayitliCallback = null;
        istemci.removeLocationUpdates(dinleyici);
    }
}"""
    bulgular = tara("KonumYoneticisi.java", kod)
    assert [(b.status, b.severity) for b in bulgular] == [("suspicious", "medium")]


def test_locationmanagercompat_statik_cagrisi_eslesir():
    """OpenTracks (GpsManager): LocationManagerCompat.requestLocationUpdates(lm, ..., this)."""
    kod = """
import android.location.LocationManager;
import androidx.core.location.LocationManagerCompat;
class GpsYoneticisi implements androidx.core.location.LocationListenerCompat {
    private LocationManager lm;
    void baslat(android.os.Handler handler) {
        LocationManagerCompat.requestLocationUpdates(lm, LocationManager.GPS_PROVIDER, istek(), handler::post, this);
    }
    void durdur() {
        LocationManagerCompat.removeUpdates(lm, this);
    }
    Object istek() { return null; }
    public void onLocationChanged(android.location.Location l) { }
}"""
    assert tara("GpsYoneticisi.java", kod) == []


def test_locationmanagercompat_kapatilmazsa_uyari_verir():
    kod = """
import android.location.LocationManager;
import androidx.core.location.LocationManagerCompat;
class GpsYoneticisi2 implements androidx.core.location.LocationListenerCompat {
    private LocationManager lm;
    void baslat(android.os.Handler handler) {
        LocationManagerCompat.requestLocationUpdates(lm, LocationManager.GPS_PROVIDER, istek(), handler::post, this);
    }
    Object istek() { return null; }
    public void onLocationChanged(android.location.Location l) { }
}"""
    bulgular = tara("GpsYoneticisi2.java", kod)
    assert [(b.rule_id, b.status) for b in bulgular] == [("LocationUpdatesNotRemoved", "confirmed")]
