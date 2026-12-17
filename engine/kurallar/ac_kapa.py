"""Konum ve sensör kurallarının ortak tabanı: "açılmış ama kapatılmamış dinleyici".

Konum ve sensör kokuları aynı kalıptadır:
    yonetici.ac(..., dinleyici, ...)      ->  requestLocationUpdates / registerListener
    yonetici.kapat(dinleyici)             ->  removeUpdates / unregisterListener

Bir açma çağrısı için, aynı dinleyiciyle yapılmış bir kapatma çağrısı dosyada hiç
yoksa bulgu üretilir. Açma ve kapatma çağrısındaki dinleyici adları karşılaştırılır
(`this` dahil). Dosyada adı bilinmeyen bir dinleyiciyi (örn. bir metot parametresini)
kapatan bir çağrı varsa, aynı nesne olabileceği için bulgu "suspicious" olur
(sarmalayıcı sınıflar: Görev 24'te OpenTracks'te görüldü).

Alt sınıflar yalnızca metot adlarını, mesajları ve "bilinçli olabilir" ipucunu
belirler (Template Method). Kuralın kendisi yine bir Strategy'dir (KokuKurali).

Düzeltme önerisi (Görev 20): açma çağrısı bir yaşam döngüsü metodundaysa
(onResume, onStart, onCreate, onStartCommand), kapatma satırı karşılık gelen metoda
(onPause, onStop, onDestroy) eklenir; o metot yoksa oluşturulur. Yönetici ve
dinleyici sınıfın alanı (ya da `this`) değilse başka metottan erişilemeyeceği için
otomatik düzeltme önerilmez.
"""
import re

from engine.bulgu import Bulgu
from engine.duzeltme import yasam_dongusune_ekle
from engine.kurallar.temel import KokuKurali
from engine.parser import Cagri, KodDosyasi, fonksiyonu, ifadesi


def _ad(metin: str) -> str:
    """Bir argümanın yalın adı: "this.dinleyici" -> "dinleyici", "this" -> "this".
    Çağrı ya da ifade olan argümanlar (örn. Looper.getMainLooper()) ad sayılmaz."""
    metin = metin.strip()
    if "=" in metin and not metin.startswith("="):       # Kotlin adlı argüman: listener = x
        metin = metin.split("=", 1)[1].strip()
    if "(" in metin or "{" in metin:
        return ""
    adlar = re.findall(r"\w+", metin)
    return adlar[-1] if adlar else ""


class AcKapaKurali(KokuKurali):
    rule_id: str = ""
    ac_metotlari: set[str] = set()
    kapat_metotlari: set[str] = set()
    en_az_arguman: int = 1

    # --- alt sınıfların doldurduğu kısımlar ---
    def uygun_mu(self, dosya: KodDosyasi, cagri: Cagri) -> bool:
        """Bu açma çağrısı gerçekten bu kokuya mı ait? (yanlış uyarıyı önlemek için)"""
        return cagri.arguman_sayisi >= self.en_az_arguman

    def kasitli_olabilir(self, dosya: KodDosyasi, cagri: Cagri) -> bool:
        """Sürekli açık kalması bilinçli olabilecek bir kullanım mı? (navigasyon, adım sayar)"""
        return False

    def mesaj(self, cagri: Cagri, durum: str, neden: str) -> str:
        raise NotImplementedError

    def kapat_metodu(self, dosya: KodDosyasi, cagri: Cagri) -> str:
        """Kapatma metodunun adı, örn. "unregisterListener"."""
        raise NotImplementedError

    def dinleyici_argumani(self, cagri: Cagri) -> str | None:
        """Açma çağrısında dinleyicinin argüman metni."""
        raise NotImplementedError

    # --- ortak mantık ---
    def kapat_dinleyicisi(self, cagri: Cagri) -> str | None:
        """Kapatma çağrısında dinleyicinin argüman metni (varsayılan: ilk argüman)."""
        return cagri.argumanlar[0] if cagri.argumanlar else None

    def kontrol_et(self, dosya: KodDosyasi) -> list[Bulgu]:
        cagrilar = dosya.cagrilar()
        kapatilanlar = set()
        belirsiz_kapatma = False      # kapatılan dinleyici bir metot parametresi: kim olduğu bilinemez
        for c in cagrilar:
            if c.metot in self.kapat_metotlari and c.argumanlar:
                ad = _ad(self.kapat_dinleyicisi(c) or "")
                if ad:
                    kapatilanlar.add(ad)
                    if ad != "this" and not dosya.tanimlar(ad):
                        belirsiz_kapatma = True

        bulgular = []
        for c in cagrilar:
            if c.metot not in self.ac_metotlari or not self.uygun_mu(dosya, c):
                continue
            dinleyici = _ad(self.dinleyici_argumani(c) or "")
            if dinleyici and dinleyici in kapatilanlar:
                continue                      # aynı dinleyici bir yerde kapatılıyor
            bulgular.append(self._bulgu(dosya, c, dinleyici, belirsiz_kapatma))
        return bulgular

    def _bulgu(self, dosya: KodDosyasi, cagri: Cagri, dinleyici: str, belirsiz_kapatma: bool) -> Bulgu:
        ifade = ifadesi(cagri.dugum)
        bas, son = ifade.start_point[0] + 1, ifade.end_point[0] + 1

        if self.kasitli_olabilir(dosya, cagri):
            durum, onem, neden = "suspicious", "medium", "kasitli"
        elif belirsiz_kapatma or self._baska_yerde_kapatilabilir(dosya, dinleyici):
            durum, onem, neden = "suspicious", "medium", "baska_sinif"
        else:
            durum, onem, neden = "confirmed", "high", ""

        bulgu = Bulgu(
            smell=self.koku, rule_id=self.rule_id, severity=onem, status=durum,
            file=dosya.goreli_yol, language=dosya.dil, line=bas, end_line=son,
            message=self.mesaj(cagri, durum, neden), before=dosya.satir_araligi(bas, son),
        )
        duzeltme = self._duzeltme(dosya, cagri)
        if duzeltme:
            f_bas, f_son, after = duzeltme
            bulgu.before = dosya.satir_araligi(f_bas, f_son)
            bulgu.after = after
            bulgu.fix = {"start_line": f_bas, "end_line": f_son}
        return bulgu

    def _duzeltme(self, dosya: KodDosyasi, cagri: Cagri):
        fn = fonksiyonu(cagri.dugum)
        dinleyici = self.dinleyici_argumani(cagri)
        if fn is None or not cagri.nesne or not dinleyici:
            return None
        # Yönetici ve dinleyici başka bir metottan da erişilebilir olmalı (alan ya da this)
        for ad in (_ad(cagri.nesne), _ad(dinleyici)):
            if ad != "this" and not any(t.alan_mi for t in dosya.tanimlar(ad)):
                return None
        nokta = "?." if dosya.dil == "kotlin" and "?." in dosya.metin(cagri.dugum) else "."
        satir = f"{cagri.nesne}{nokta}{self.kapat_metodu(dosya, cagri)}({dinleyici.strip()})"
        return yasam_dongusune_ekle(dosya, fn, satir)

    def _baska_yerde_kapatilabilir(self, dosya: KodDosyasi, dinleyici: str) -> bool:
        """Dinleyici `this`, yerel değişken ya da private alansa başka sınıf kapatamaz.
        Dışarıdan gelen, bulunamayan ya da private olmayan bir alansa kapatma başka
        bir dosyada olabilir."""
        if dinleyici == "this":
            return False
        tanimlar = dosya.tanimlar(dinleyici) if dinleyici else []
        return not (tanimlar and all((not t.alan_mi) or t.ozel_mi for t in tanimlar))
