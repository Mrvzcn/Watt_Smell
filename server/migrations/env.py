"""Alembic çalışma ortamı: veritabanı adresini ve tabloların tanımını sunucudan alır."""
from alembic import context

from server.veritabani import Taban, motor

hedef = Taban.metadata


def cevrimdisi() -> None:
    context.configure(url=str(motor.url), target_metadata=hedef, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def _calistir(baglanti) -> None:
    # render_as_batch: SQLite'ta sütun değiştirmek için gerekli (PostgreSQL'i etkilemez).
    context.configure(connection=baglanti, target_metadata=hedef, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def cevrimici() -> None:
    # Testler kendi bağlantılarını verebilir (server/tests/test_migration.py).
    verilen = context.config.attributes.get("connection")
    if verilen is not None:
        _calistir(verilen)
        return
    with motor.connect() as baglanti:
        _calistir(baglanti)


if context.is_offline_mode():
    cevrimdisi()
else:
    cevrimici()
