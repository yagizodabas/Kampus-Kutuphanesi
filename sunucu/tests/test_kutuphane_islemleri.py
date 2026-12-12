from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.guvenlik import token_uret
from app.orm_modeller import Kullanici, Nusha, Odunc


@pytest.fixture
def roller(motor, ayarlar):
    with Session(motor) as db, db.begin():
        kutuphaneci = Kullanici(kullanici_adi='test.kutuphaneci', sifre_ozeti='kullanilmaz', rol='kutuphaneci')
        uye = Kullanici(kullanici_adi='test.uye', sifre_ozeti='kullanilmaz', rol='uye')
        db.add_all([kutuphaneci, uye])
        db.flush()
        return (
            {'Authorization': f'Bearer {token_uret(kutuphaneci.id, ayarlar)}'},
            {'Authorization': f'Bearer {token_uret(uye.id, ayarlar)}'},
            uye.id,
        )


def kitap_verisi():
    return {'baslik': 'Kitap testi', 'yazar': 'Yazar testi', 'isbn': '9786059900001', 'yayinYili': 2024, 'kategori': 'Test'}


def raftakiler(motor):
    with Session(motor) as db:
        return list(db.execute(select(Nusha.id, Nusha.kitap_id).where(Nusha.durum == 'rafta').order_by(Nusha.id)))


def test_katalog_yonetimi_rol_ister(client, roller):
    _, uye_yetkisi, _ = roller
    veri = {**kitap_verisi(), 'ilkNusha': {'barkod': 'TEST-1'}}
    assert client.post('/kitaplar', json=veri).status_code == 401
    assert client.post('/kitaplar', json=veri, headers=uye_yetkisi).status_code == 403
    assert client.get('/oduncler', headers=uye_yetkisi).status_code == 403


def test_kitap_ve_nusha_crud(client, roller):
    yetki, _, _ = roller
    veri = kitap_verisi()
    assert client.post('/kitaplar', json=veri, headers=yetki).status_code == 422
    olustur = client.post('/kitaplar', json={**veri, 'ilkNusha': {'barkod': 'TEST-1'}}, headers=yetki)
    assert olustur.status_code == 201
    kitap = olustur.json()
    kitap_yolu = f"/kitaplar/{kitap['id']}"
    assert kitap['toplamNushaSayisi'] == 1
    assert client.delete(f"/nushalar/{kitap['nushalar'][0]['id']}", headers=yetki).status_code == 409
    assert client.put(kitap_yolu, json={**veri, 'baslik': 'Yeni başlık'}, headers=yetki).json()['baslik'] == 'Yeni başlık'

    ekle = client.post(f'{kitap_yolu}/nushalar', json={'barkod': 'TEST-2'}, headers=yetki)
    assert ekle.status_code == 201
    nusha_yolu = f"/nushalar/{ekle.json()['id']}"
    duzenle = client.patch(nusha_yolu, json={'barkod': 'TEST-3', 'durum': 'kayip'}, headers=yetki)
    assert duzenle.json()['durum'] == 'kayip'
    assert client.delete(nusha_yolu, headers=yetki).status_code == 204
    assert client.delete(kitap_yolu, headers=yetki).status_code == 204
    assert client.get(kitap_yolu).status_code == 404


def test_cift_isbn_ve_cift_barkod_409(client, roller):
    yetki, _, _ = roller
    veri = kitap_verisi()
    assert client.post('/kitaplar', json={**veri, 'ilkNusha': {'barkod': 'XR'}}, headers=yetki).status_code == 201
    assert client.post('/kitaplar', json={**veri, 'ilkNusha': {'barkod': 'YR'}}, headers=yetki).status_code == 409
    assert client.post('/kitaplar', json={**veri, 'isbn': '9786059900002', 'ilkNusha': {'barkod': 'XR'}}, headers=yetki).status_code == 409
    assert client.get('/kitaplar?kategori=Test').json()['toplam'] == 1


def test_odunc_iade_ve_gecmis(client, roller, motor):
    yetki, _, uye_id = roller
    nusha_id, kitap_id = raftakiler(motor)[0]
    veri = {'nushaId': nusha_id, 'kullaniciId': uye_id}
    ac = client.post('/oduncler', json=veri, headers=yetki)
    assert ac.status_code == 201
    assert ac.json()['sonIadeTarihi'] == (date.today() + timedelta(days=14)).isoformat()
    assert client.post('/oduncler', json=veri, headers=yetki).status_code == 409
    assert client.delete(f'/kitaplar/{kitap_id}', headers=yetki).status_code == 409

    iade_yolu = f"/oduncler/{ac.json()['id']}/iade"
    iade = client.post(iade_yolu, headers=yetki)
    assert iade.status_code == 200 and iade.json()['durum'] == 'iade_edildi'
    assert iade.json()['iadeTarihi'] == date.today().isoformat()
    assert client.post(iade_yolu, headers=yetki).status_code == 409
    assert client.delete(f'/nushalar/{nusha_id}', headers=yetki).status_code == 409
    assert client.post('/oduncler', json=veri, headers=yetki).status_code == 201
    assert [o['durum'] for o in client.get('/oduncler', headers=yetki).json()] == ['aktif', 'iade_edildi']


def test_ayni_nusha_es_zamanli_odunc_alinamaz(client, roller, motor):
    yetki, _, uye_id = roller
    nusha_id, _ = raftakiler(motor)[0]
    veri = {'nushaId': nusha_id, 'kullaniciId': uye_id}
    with ThreadPoolExecutor(max_workers=2) as havuz:
        kodlar = list(havuz.map(lambda _: client.post('/oduncler', json=veri, headers=yetki).status_code, range(2)))
    assert sorted(kodlar) == [201, 409]


def test_dorduncu_odunc_409_ve_nusha_rafta_kalir(client, roller, motor):
    yetki, _, uye_id = roller
    nushalar = raftakiler(motor)[:4]
    for kimlik, _ in nushalar[:3]:
        assert client.post('/oduncler', json={'nushaId': kimlik, 'kullaniciId': uye_id}, headers=yetki).status_code == 201
    kimlik, _ = nushalar[3]
    assert client.post('/oduncler', json={'nushaId': kimlik, 'kullaniciId': uye_id}, headers=yetki).status_code == 409
    with Session(motor) as db:
        assert db.get(Nusha, kimlik).durum == 'rafta'


def test_gecikme_filtresi_yalniz_aktif_gecikenleri_gosterir(client, roller, motor):
    yetki, _, uye_id = roller
    ilki, ikincisi, ucuncusu = [n[0] for n in raftakiler(motor)[:3]]
    with Session(motor) as db, db.begin():
        uye = db.get(Kullanici, uye_id)
        gecikmis = Odunc.baslat(db.get(Nusha, ilki), uye, date.today() - timedelta(days=16))
        zamaninda = Odunc.baslat(db.get(Nusha, ikincisi), uye, date.today())
        iade = Odunc.baslat(db.get(Nusha, ucuncusu), uye, date.today() - timedelta(days=22))
        iade.durum, iade.iade_tarihi, iade.nusha.durum = 'iade_edildi', date.today(), 'rafta'
        db.add_all([gecikmis, zamaninda, iade])
        db.flush()
        geciken_id = gecikmis.id
    cevap = client.get('/oduncler?gecikmis=true', headers=yetki)
    assert [o['id'] for o in cevap.json()] == [geciken_id]


def test_sqlite_kismi_indeks_iki_aktif_odunc_kaydini_engeller(roller, motor):
    _, _, uye_id = roller
    nusha_id, _ = raftakiler(motor)[0]
    with pytest.raises(IntegrityError), Session(motor) as db, db.begin():
        for _ in range(2):
            db.add(Odunc(nusha_id=nusha_id, kullanici_id=uye_id, alis_tarihi=date.today(), son_iade_tarihi=date.today()))
