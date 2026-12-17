"""WakeLock kokusu: kilit alınıyor (acquire) ama düzgün bırakılmıyor (release).

İki durum aranır (kural adları docs/sample-result.json ile aynı):

1. WakeLockNotReleased — acquire() var, aynı kilit için dosyada hiç release() yok.
   - acquire() argümansızsa: önem "high". Kilit sonsuza kadar açık kalabilir.
   - acquire(zamanAsimi) ise: önem "low". Kilit en geç süre dolunca bırakılır.
   - Kilit private olmayan bir sınıf alanındaysa ya da dışarıdan geliyorsa durum
     "suspicious", önem en fazla "medium": başka bir sınıf release() çağırıyor
     olabilir, tree-sitter bunu göremez.

2. WakeLockNotReleasedOnError — acquire() ile release() aynı blokta art arda, araya
   en az bir ifade giriyor ama release() bir finally bloğunda değil. Aradaki kod hata verirse
   release() çalışmaz. Önem "medium".

Düzeltme önerisi (Görev 20): acquire()'dan sonraki iş try { } içine alınır,
release() finally { } içine konur. 1. durumda acquire() fonksiyonun son satırıysa
(örn. onCreate'te alınıp başka yerde bırakılması gereken bir alan) otomatik
düzeltme önerilmez; after ve fix null kalır.

Yalnızca `newWakeLock(...)` sonucunun atandığı değişkenler izlenir. Böylece
Semaphore.acquire() gibi WakeLock'la ilgisi olmayan çağrılar yanlış uyarı vermez.

Sınırlılıklar (raporda yazılacak):
- Türler çözülmez; kilit başka dosyada oluşturulup buraya parametre olarak geliyorsa
  izlenmez.
- Kotlin'deki `newWakeLock(...).apply { acquire() }` kalıbı şimdilik izlenmez.
- if/else dalları ayrı ayrı incelenmez: release() herhangi bir dalda varsa
  "bırakılıyor" sayılır.
"""
from engine.bulgu import Bulgu
from engine.duzeltme import try_finally_ile_sar
from engine.kurallar.temel import KokuKurali
from engine.parser import Cagri, KodDosyasi, fonksiyonu, ifadesi


def _ayni_dugum(a, b) -> bool:
    if a is None or b is None:
        return a is b
    return (a.start_byte, a.end_byte, a.type) == (b.start_byte, b.end_byte, b.type)


class WakeLockKurali(KokuKurali):
    koku = "wakelock"

    def kontrol_et(self, dosya: KodDosyasi) -> list[Bulgu]:
        cagrilar = dosya.cagrilar()
        kilitler = {dosya.atanan_degisken(c) for c in cagrilar if c.metot == "newWakeLock"}
        kilitler.discard(None)
        kilitler.discard("")

        bulgular = []
        for ad in sorted(kilitler):
            alanlar = [c for c in cagrilar if c.metot == "acquire" and c.degisken == ad]
            birakmalar = [c for c in cagrilar if c.metot == "release" and c.degisken == ad]
            for acq in alanlar:
                if not birakmalar:
                    bulgular.append(self._hic_birakilmiyor(dosya, ad, acq))
                else:
                    b = self._hata_olursa_birakilmiyor(dosya, ad, acq, birakmalar)
                    if b:
                        bulgular.append(b)
        return bulgular

    # --- 1. durum ---
    def _hic_birakilmiyor(self, dosya: KodDosyasi, ad: str, acq: Cagri) -> Bulgu:
        ifade = ifadesi(acq.dugum)
        bas, son = ifade.start_point[0] + 1, ifade.end_point[0] + 1
        zaman_asimli = acq.arguman_sayisi > 0

        if zaman_asimli:
            onem = "low"
            mesaj = (f"{acq.nesne}.acquire() zaman aşımıyla çağrılıyor ama {ad}.release() hiçbir yerde "
                     f"çağrılmıyor. Kilit ancak süre dolunca bırakılır; o süre boyunca telefon uyuyamaz.")
        else:
            onem = "high"
            mesaj = (f"{acq.nesne}.acquire() çağrılıyor ama bu dosyada {ad}.release() hiçbir yerde "
                     f"çağrılmıyor. Telefon ekran kapalıyken de uyuyamaz ve pil boşa harcanır.")

        durum = self._durum(dosya, ad)
        if durum == "suspicious":
            onem = "medium" if onem == "high" else onem
            mesaj += " Kilit başka bir sınıfta bırakılıyor olabilir; kontrol edin."

        bulgu = Bulgu(
            smell=self.koku, rule_id="WakeLockNotReleased", severity=onem, status=durum,
            file=dosya.goreli_yol, language=dosya.dil, line=bas, end_line=son,
            message=mesaj, before=dosya.satir_araligi(bas, son),
        )
        return self._duzeltme_ekle(dosya, bulgu, try_finally_ile_sar(
            dosya, ifade, self._birakma_satiri(dosya, acq)))

    @staticmethod
    def _birakma_satiri(dosya: KodDosyasi, acq: Cagri) -> str:
        if dosya.dil == "kotlin":
            nokta = "?." if "?." in dosya.metin(acq.dugum) else "."
            return f"{acq.nesne}{nokta}release()"
        return f"{acq.nesne}.release();"

    @staticmethod
    def _duzeltme_ekle(dosya: KodDosyasi, bulgu: Bulgu, sonuc) -> Bulgu:
        if sonuc is None:
            return bulgu
        bas, son, after = sonuc
        bulgu.before = dosya.satir_araligi(bas, son)
        bulgu.after = after
        bulgu.fix = {"start_line": bas, "end_line": son}
        return bulgu

    def _durum(self, dosya: KodDosyasi, ad: str) -> str:
        tanimlar = dosya.tanimlar(ad)
        if not tanimlar:
            return "suspicious"
        if all((not t.alan_mi) or t.ozel_mi for t in tanimlar):
            return "confirmed"   # yerel değişken ya da private alan: başkası bırakamaz
        return "suspicious"

    # --- 2. durum ---
    def _hata_olursa_birakilmiyor(self, dosya, ad, acq, birakmalar) -> Bulgu | None:
        if acq.arguman_sayisi > 0:
            return None          # zaman aşımı zaten bir güvence
        fn = fonksiyonu(acq.dugum)
        ayni_fonksiyonda = [r for r in birakmalar if _ayni_dugum(fonksiyonu(r.dugum), fn)]
        if not ayni_fonksiyonda:
            return None          # örn. onResume'da al, onPause'da bırak: doğru kullanım
        if any(r.finally_icinde for r in ayni_fonksiyonda):
            return None
        sonraki = [r for r in ayni_fonksiyonda if r.dugum.start_byte > acq.dugum.end_byte]
        if not sonraki:
            return None
        rel = sonraki[0]

        acq_ifade, rel_ifade = ifadesi(acq.dugum), ifadesi(rel.dugum)
        bas, son = acq_ifade.start_point[0] + 1, rel_ifade.end_point[0] + 1
        if not _ayni_dugum(acq_ifade.parent, rel_ifade.parent):
            return None          # farklı bloklarda (örn. if / else dalları): araya iş girmiyor
        arada, d = [], acq_ifade.next_named_sibling
        while d is not None and not _ayni_dugum(d, rel_ifade):
            if "comment" not in d.type:
                arada.append(d)
            d = d.next_named_sibling
        if not arada:
            return None          # acquire(); release(); arka arkaya: risk yok

        bulgu = Bulgu(
            smell=self.koku, rule_id="WakeLockNotReleasedOnError", severity="medium",
            status="confirmed", file=dosya.goreli_yol, language=dosya.dil, line=bas, end_line=son,
            message=(f"{ad}.release() yalnızca aradaki kod sorunsuz çalışırsa çağrılıyor. "
                     f"Arada bir hata olursa kilit açık kalır. release() bir finally bloğuna taşınmalı."),
            before=dosya.satir_araligi(bas, son),
        )
        return self._duzeltme_ekle(dosya, bulgu, try_finally_ile_sar(
            dosya, acq_ifade, dosya.metin(rel_ifade).strip(), mevcut_birakma=rel_ifade))
