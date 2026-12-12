from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guvenlik import sifre_dogrula, sifre_ozetle, token_uret
from app.orm_modeller import Kullanici


TEST_SIFRESI = 'ornek-sifre-2026'


@pytest.fixture(scope='module')
def test_sifre_ozeti():
    return sifre_ozetle(TEST_SIFRESI)


@pytest.fixture
def uye_id(motor, test_sifre_ozeti):
    with Session(motor) as db, db.begin():
        kullanici = Kullanici(kullanici_adi='uye', sifre_ozeti=test_sifre_ozeti, rol='uye')
        db.add(kullanici)
        db.flush()
        return kullanici.id


@pytest.fixture
def kutuphaneci_id(motor, test_sifre_ozeti):
    with Session(motor) as db, db.begin():
        kullanici = Kullanici(kullanici_adi='kutuphaneci', sifre_ozeti=test_sifre_ozeti, rol='kutuphaneci')
        db.add(kullanici)
        db.flush()
        return kullanici.id


def yetki(token):
    return {'Authorization': f'Bearer {token}'}


def test_kayit_uye_olusturur_ve_sifreyi_ozetler(client, motor):
    cevap = client.post('/auth/kayit', json={'kullaniciAdi': 'Yeni.Uye', 'sifre': TEST_SIFRESI})
    assert cevap.status_code == 201
    assert cevap.json() == {'id': 1, 'kullaniciAdi': 'yeni.uye', 'rol': 'uye'}
    with Session(motor) as db:
        kullanici = db.scalar(select(Kullanici).where(Kullanici.kullanici_adi == 'yeni.uye'))
        assert kullanici.sifre_ozeti != TEST_SIFRESI
        assert sifre_dogrula(TEST_SIFRESI, kullanici.sifre_ozeti)


def test_ayni_kullanici_adi_buyuk_harfle_de_409(client, uye_id):
    cevap = client.post('/auth/kayit', json={'kullaniciAdi': 'UYE', 'sifre': TEST_SIFRESI})
    assert cevap.status_code == 409


def test_kayit_rol_secmeye_izin_vermez_422(client):
    cevap = client.post('/auth/kayit', json={
        'kullaniciAdi': 'deneme', 'sifre': TEST_SIFRESI, 'rol': 'kutuphaneci',
    })
    assert cevap.status_code == 422


def test_hatali_sifre_girdisi_cevapta_yer_almaz(client):
    cevap = client.post('/auth/kayit', json={'kullaniciAdi': 'deneme', 'sifre': 'ab12'})
    assert cevap.status_code == 422
    assert 'ab12' not in cevap.text


def test_form_encoded_giris_ve_ben(client, uye_id):
    giris = client.post('/auth/token', data={'username': 'UYE', 'password': TEST_SIFRESI})
    assert giris.status_code == 200
    assert giris.json()['token_type'] == 'bearer'
    hesap = client.get('/auth/ben', headers=yetki(giris.json()['access_token']))
    assert hesap.status_code == 200
    assert hesap.json() == {'id': uye_id, 'kullaniciAdi': 'uye', 'rol': 'uye'}


def test_yanlis_sifre_401(client, uye_id):
    cevap = client.post('/auth/token', data={'username': 'uye', 'password': 'yanlis'})
    assert cevap.status_code == 401
    assert cevap.headers['WWW-Authenticate'] == 'Bearer'


def test_token_olmadan_kutuphaneci_paneli_401(client):
    assert client.get('/kutuphaneci/ozet').status_code == 401


def test_gecersiz_token_401(client):
    assert client.get('/auth/ben', headers=yetki('gecersiz-token')).status_code == 401


def test_suresi_dolan_token_401(client, ayarlar, uye_id):
    token = jwt.encode(
        {'sub': str(uye_id), 'exp': datetime.now(UTC) - timedelta(seconds=1)},
        ayarlar.secret_key.get_secret_value(), algorithm='HS256',
    )
    assert client.get('/auth/ben', headers=yetki(token)).status_code == 401


def test_uye_kutuphaneci_panelini_goremez_403(client, ayarlar, uye_id):
    assert client.get('/kutuphaneci/ozet', headers=yetki(token_uret(uye_id, ayarlar))).status_code == 403


def test_kutuphaneci_katalog_ozetini_gorur(client, ayarlar, kutuphaneci_id):
    cevap = client.get('/kutuphaneci/ozet', headers=yetki(token_uret(kutuphaneci_id, ayarlar)))
    assert cevap.status_code == 200
    assert cevap.json() == {'kitapSayisi': 9, 'rafta': 8, 'oduncte': 6, 'kayip': 1}
