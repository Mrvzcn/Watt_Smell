"""Motorun kullandığı kurallar. Yeni bir koku eklemek için listeye ekleyin.

Görev 17'de LocationKurali ve SensorKurali buraya eklenecek.
"""
from engine.kurallar.temel import KokuKurali
from engine.kurallar.wakelock import WakeLockKurali

TUM_KURALLAR: list[KokuKurali] = [
    WakeLockKurali(),
]
