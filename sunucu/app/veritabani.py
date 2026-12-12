from collections.abc import Iterator
from pathlib import Path
from sqlite3 import LEGACY_TRANSACTION_CONTROL
from unicodedata import normalize

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def turkce_kucuk_harf(metin: str) -> str:
    return normalize('NFC', metin).replace('I', 'ı').replace('İ', 'i').lower()


class Base(DeclarativeBase):
    pass


def sqlite_motoru_olustur(dosya: Path) -> Engine:
    motor = create_engine(URL.create('sqlite', database=str(dosya)), connect_args={'autocommit': LEGACY_TRANSACTION_CONTROL})

    @event.listens_for(motor, 'connect')
    def yabanci_anahtarlari_etkinlestir(baglanti, _kayit):
        baglanti.execute('PRAGMA foreign_keys=ON').close()
        baglanti.create_function('turkce_kucuk_harf', 1, turkce_kucuk_harf, deterministic=True)

    return motor


engine = sqlite_motoru_olustur(Path(__file__).resolve().parents[1] / 'kutuphane.db')
SessionLocal = sessionmaker(bind=engine)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def yazma_islemi_baslat(db: Session) -> None:
    # SQLite'ta kontrol ve yazma arasına başka bir yazma işlemi girmesin.
    # Bu sürücü kipinde önceki kimlik SELECT'i fiziksel transaction başlatmaz.
    db.connection().exec_driver_sql('BEGIN IMMEDIATE')
