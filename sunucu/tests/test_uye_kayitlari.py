from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guvenlik import token_uret
from app.orm_modeller import Kitap, Kullanici, Nusha, Odunc


@pytest.fixture
def hesaplar(motor, ayarlar):
    with Session(motor) as db, db.begin():
        kullanicilar = [
            Kullanici(kullanici_adi='uye.bir', sifre_ozeti='kullanilmaz', rol='uye'),
            Kullanici(kullanici_adi='uye.iki', sifre_ozeti='kullanilmaz', rol='uye'),
            Kullanici(kullanici_adi='kutuphane', sifre_ozeti='kullanilmaz', rol='kutuphaneci'),
        ]
        db.add_all(kullanicilar)
        db.flush()
        return [(k.id, {'Authorization': f'Bearer {token_uret(k.id, ayarlar)}'}) for k in kullanicilar]


@pytest.fixture
def dolu_kitap_id(motor):
    with Session(motor) as db:
        return db.scalar(select(Kitap.id).where(Kitap.baslik == 'Bilimsel Araştırma Yöntemleri'))


def test_rezervasyon_yetki_denetime_tabi(client, hesaplar, dolu_kitap_id):
    _, kutuphaneci = hesaplar[2]
    assert client.post('/rezervasyonlar', json={'kitapId': dolu_kitap_id}).status_code == 401
    assert client.post('/rezervasyonlar', json={'kitapId': dolu_kitap_id}, headers=kutuphaneci).status_code == 403
    assert client.get('/oduncler/benim').status_code == 401
    assert client.get('/oduncler/benim', headers=kutuphaneci).status_code == 403


def test_raftaki_kitap_rezerve_edilemez(client, hesaplar, motor):
    _, yetki = hesaplar[0]
    with Session(motor) as db:
        kitap_id = db.scalar(select(Nusha.kitap_id).where(Nusha.durum == 'rafta').limit(1))
    assert client.post('/rezervasyonlar', json={'kitapId': kitap_id}, headers=yetki).status_code == 409
    assert client.post('/rezervasyonlar', json={'kitapId': 10000}, headers=yetki).status_code == 404


def test_rezervasyon_olusturma_ve_cift_kayit(client, hesaplar, dolu_kitap_id):
    _, birinci = hesaplar[0]
    _, ikinci = hesaplar[1]
    veri = {'kitapId': dolu_kitap_id}
    cevap = client.post('/rezervasyonlar', json=veri, headers=birinci)
    assert cevap.status_code == 201
    assert cevap.json()['durum'] == 'bekliyor'
    assert cevap.json()['olusturmaZamani'].endswith('Z')
    assert client.post('/rezervasyonlar', json=veri, headers=birinci).status_code == 409
    assert client.post('/rezervasyonlar', json=veri, headers=ikinci).status_code == 201
    assert client.get('/rezervasyonlar/benim', headers=birinci).json() == [cevap.json()]


def test_sahibi_iptal_eder_gecmis_kalir_ve_yeniden_rezerve_edebilir(client, hesaplar, dolu_kitap_id):
    _, birinci = hesaplar[0]
    _, ikinci = hesaplar[1]
    veri = {'kitapId': dolu_kitap_id}
    cevap = client.post('/rezervasyonlar', json=veri, headers=birinci)
    yol = f"/rezervasyonlar/{cevap.json()['id']}"
    assert client.delete(yol, headers=ikinci).status_code == 403
    assert client.get('/rezervasyonlar/benim', headers=ikinci).json() == []
    assert client.delete(yol, headers=birinci).status_code == 204
    assert client.delete(yol, headers=birinci).status_code == 204
    assert client.get('/rezervasyonlar/benim', headers=birinci).json()[0]['durum'] == 'iptal'
    assert client.post('/rezervasyonlar', json=veri, headers=birinci).status_code == 201


def test_es_zamanli_rezervasyonda_tek_aktif_kayit(client, hesaplar, dolu_kitap_id):
    _, yetki = hesaplar[0]
    with ThreadPoolExecutor(max_workers=2) as havuz:
        kodlar = list(havuz.map(lambda _: client.post('/rezervasyonlar', json={'kitapId': dolu_kitap_id}, headers=yetki).status_code, range(2)))
    assert sorted(kodlar) == [201, 409]


def test_uye_yalniz_kendi_odunc_gecmisini_ve_gecikmesini_gorur(client, hesaplar, motor):
    birinci_id, birinci = hesaplar[0]
    ikinci_id, ikinci = hesaplar[1]
    with Session(motor) as db, db.begin():
        nushalar = list(db.scalars(select(Nusha).where(Nusha.durum == 'rafta').limit(2)))
        gecikmis = Odunc.baslat(nushalar[0], db.get(Kullanici, birinci_id), date.today() - timedelta(days=18))
        diger = Odunc.baslat(nushalar[1], db.get(Kullanici, ikinci_id), date.today())
        db.add_all([gecikmis, diger])
        barkod = nushalar[0].barkod
    veri = client.get('/oduncler/benim', headers=birinci).json()
    assert [(odunc['barkod'], odunc['gecikmis']) for odunc in veri] == [(barkod, True)]
    assert client.get('/oduncler/benim', headers=ikinci).json()[0]['barkod'] != barkod
