"""Motorun kullandığı kurallar. Yeni bir koku eklemek için listeye ekleyin."""
from engine.kurallar.konum import KonumKurali
from engine.kurallar.sensor import SensorKurali
from engine.kurallar.temel import KokuKurali
from engine.kurallar.wakelock import WakeLockKurali

TUM_KURALLAR: list[KokuKurali] = [
    WakeLockKurali(),
    KonumKurali(),
    SensorKurali(),
]
