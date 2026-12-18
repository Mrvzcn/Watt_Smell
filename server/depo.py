"""Analizlerin saklandığı yer (Görev 21). Repository kalıbı.

Sunucunun geri kalanı yalnızca `AnalizDeposu` arayüzünü bilir. Şimdilik analizler
bellekte tutulur (`BellekDeposu`): sunucu yeniden başlayınca silinirler.
Veritabanı görevinde aynı metotları SQLAlchemy ile gerçekleyen bir sınıf yazılıp
`main.py` içindeki tek satır değiştirilecek; testler bellekteki sürümü kullanmaya devam eder.
"""
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class KayitliAnaliz:
    sonuc: dict                          # ortak veri biçimindeki analiz sonucu
    dosyalar: dict[str, str]             # uyarı çıkan dosyaların metni: {"app/X.kt": "..."}
    uygulanan: set[str] = field(default_factory=set)     # düzeltmesi uygulanan uyarılar
    yok_sayilan: set[str] = field(default_factory=set)   # yok sayılan uyarılar

    @property
    def kimlik(self) -> str:
        return self.sonuc["analysis_id"]

    def uyari(self, uyari_id: str) -> dict | None:
        return next((u for u in self.sonuc["findings"] if u["id"] == uyari_id), None)


class AnalizDeposu(Protocol):
    def kaydet(self, analiz: KayitliAnaliz) -> None: ...
    def getir(self, kimlik: str) -> KayitliAnaliz | None: ...
    def son(self) -> KayitliAnaliz | None: ...


class BellekDeposu:
    """Son `kapasite` analizi bellekte tutar; dolunca en eskisi silinir."""

    def __init__(self, kapasite: int = 100):
        self._kapasite = kapasite
        self._analizler: OrderedDict[str, KayitliAnaliz] = OrderedDict()
        self._kilit = threading.Lock()   # FastAPI istekleri ayrı iş parçacıklarında çalışır

    def kaydet(self, analiz: KayitliAnaliz) -> None:
        with self._kilit:
            self._analizler[analiz.kimlik] = analiz
            self._analizler.move_to_end(analiz.kimlik)
            while len(self._analizler) > self._kapasite:
                self._analizler.popitem(last=False)

    def getir(self, kimlik: str) -> KayitliAnaliz | None:
        with self._kilit:
            return self._analizler.get(kimlik)

    def son(self) -> KayitliAnaliz | None:
        with self._kilit:
            return next(reversed(self._analizler.values()), None)
