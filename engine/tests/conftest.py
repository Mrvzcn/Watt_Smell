"""Testlerin `import engine` diyebilmesi için depo kökünü Python yoluna ekler."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
