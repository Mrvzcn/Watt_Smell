"""Bütün koku kurallarının ortak yapısı (Strategy kalıbı).

Her koku ayrı bir sınıftır ve aynı `kontrol_et` metodunu sağlar. Analiz motoru
kuralların içini bilmez; listedeki her kurala dosyayı verir ve bulguları toplar.
Yeni bir koku eklemek için yalnızca yeni bir alt sınıf yazıp kurallar/__init__.py
dosyasındaki listeye eklemek yeter.
"""
from abc import ABC, abstractmethod

from engine.bulgu import Bulgu
from engine.parser import KodDosyasi


class KokuKurali(ABC):
    koku: str = ""      # wakelock | location | sensor

    @abstractmethod
    def kontrol_et(self, dosya: KodDosyasi) -> list[Bulgu]:
        """Dosyadaki bu kokuya ait bulguları döndürür. Bulgu yoksa boş liste."""
