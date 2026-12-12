from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ayarlar import Ayarlar, get_ayarlar
from app.main import app
from app.tohum import tohum_verisi_ekle
from app.veritabani import Base, get_db, sqlite_motoru_olustur


@pytest.fixture
def motor(tmp_path):
    engine = sqlite_motoru_olustur(tmp_path / 'test.db')
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        tohum_verisi_ekle(db)
    yield engine
    engine.dispose()


@pytest.fixture
def ayarlar():
    return Ayarlar(secret_key=token_urlsafe(48))


@pytest.fixture
def client(motor, ayarlar):
    def test_db():
        with Session(motor) as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    app.dependency_overrides[get_ayarlar] = lambda: ayarlar
    istemci = TestClient(app)
    try:
        yield istemci
    finally:
        istemci.close()
        app.dependency_overrides.pop(get_db)
        app.dependency_overrides.pop(get_ayarlar)
