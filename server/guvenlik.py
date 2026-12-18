"""Yüklenen zip dosyalarının güvenli açılması (Görev 18).

Kural: yüklenen kod hiçbir zaman çalıştırılmaz. Zip'ten yalnızca .java ve .kt
dosyaları çıkarılır; geri kalan her şey (derlenmiş dosyalar, betikler, resimler)
hiç diske yazılmaz.

Korunduğumuz saldırılar:
- Zip Slip: "../../windows/system32/x" gibi adlarla hedef klasörün dışına yazmak.
- Zip bombası: birkaç KB'lık zip'in açılınca gigabaytlarca yer kaplaması.
- Çok sayıda dosya: milyonlarca küçük dosyayla sunucuyu yormak.
- Sembolik bağlantılar: zip içinden sunucudaki başka dosyalara bağlantı.
"""
import stat
import zipfile
from pathlib import Path, PurePosixPath

from engine.parser import DILLER

EN_BUYUK_ZIP = 50 * 1024 * 1024          # yüklenen zip (arayüzdeki sınırla aynı)
EN_BUYUK_ACILMIS = 200 * 1024 * 1024     # açılmış .java/.kt dosyalarının toplamı
EN_BUYUK_TEK_DOSYA = 5 * 1024 * 1024     # tek bir kaynak dosyası
EN_FAZLA_GIRDI = 50_000                  # zip içindeki toplam girdi (klasörler dahil)
PARCA = 64 * 1024


class GuvenlikHatasi(ValueError):
    """Zip reddedildi. Mesaj kullanıcıya gösterilir."""


def _guvenli_yol(ad: str) -> PurePosixPath | None:
    """Zip içindeki adı kontrol eder. Tehlikeliyse GuvenlikHatasi, atlanacaksa None."""
    ad = ad.replace("\\", "/")              # Windows'ta hazırlanmış zip'ler
    yol = PurePosixPath(ad)
    if yol.is_absolute() or (len(ad) > 1 and ad[1] == ":"):   # /etc/x ya da C:/x
        raise GuvenlikHatasi(f"Zip içinde mutlak yol var: {ad}")
    if ".." in yol.parts:
        raise GuvenlikHatasi(f"Zip içinde klasör dışına çıkan yol var: {ad}")
    return yol


def zip_ac(zip_yolu: Path, hedef: Path) -> int:
    """Zip'teki .java/.kt dosyalarını hedef klasöre güvenle çıkarır.

    Çıkarılan dosya sayısını döndürür. Bir sorun varsa GuvenlikHatasi fırlatır.
    """
    try:
        arsiv = zipfile.ZipFile(zip_yolu)
    except zipfile.BadZipFile:
        raise GuvenlikHatasi("Dosya geçerli bir zip değil.") from None

    hedef = hedef.resolve()
    toplam = 0
    cikarilan = 0
    with arsiv:
        girdiler = arsiv.infolist()
        if len(girdiler) > EN_FAZLA_GIRDI:
            raise GuvenlikHatasi(f"Zip'te çok fazla dosya var (en fazla {EN_FAZLA_GIRDI}).")

        for girdi in girdiler:
            yol = _guvenli_yol(girdi.filename)
            if girdi.is_dir():
                continue
            # Unix'te hazırlanmış zip'lerde dosya türü üst 16 bitte saklanır.
            if stat.S_ISLNK(girdi.external_attr >> 16):
                continue  # sembolik bağlantıları hiç açma
            if yol.suffix.lower() not in DILLER:
                continue  # yalnızca kaynak kodu

            cikis = (hedef / yol).resolve()
            if not cikis.is_relative_to(hedef):   # son bir kez daha kontrol
                raise GuvenlikHatasi(f"Zip içinde klasör dışına çıkan yol var: {girdi.filename}")

            # Başlıktaki boyuta güvenmiyoruz (sahte olabilir): okurken sayıyoruz.
            cikis.parent.mkdir(parents=True, exist_ok=True)
            dosya_boyutu = 0
            with arsiv.open(girdi) as kaynak, open(cikis, "wb") as yaz:
                while parca := kaynak.read(PARCA):
                    dosya_boyutu += len(parca)
                    toplam += len(parca)
                    if dosya_boyutu > EN_BUYUK_TEK_DOSYA:
                        raise GuvenlikHatasi(f"Zip içindeki bir dosya çok büyük: {girdi.filename}")
                    if toplam > EN_BUYUK_ACILMIS:
                        raise GuvenlikHatasi("Zip açılınca çok büyük (zip bombası olabilir).")
                    yaz.write(parca)
            cikarilan += 1
    return cikarilan
