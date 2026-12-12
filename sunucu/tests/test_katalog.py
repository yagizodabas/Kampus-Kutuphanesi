import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.orm_modeller import Kitap, Nusha
from app.tohum import tohum_verisi_ekle


def test_ziyaretci_katalogu_gorur(client):
    cevap = client.get('/kitaplar')
    assert cevap.status_code == 200
    veri = cevap.json()
    assert veri['toplam'] == 9
    assert len(veri['kayitlar']) == 6
    assert 'yayinYili' in veri['kayitlar'][0]


def test_kategori_ve_sayfalama_birlikte_calisir(client):
    sorgu = {'kategori': 'Bilgisayar Bilimleri', 'boyut': 2}
    ilk = client.get('/kitaplar', params=sorgu).json()
    ikinci = client.get('/kitaplar', params={**sorgu, 'sayfa': 2}).json()
    assert ilk['toplam'] == ikinci['toplam'] == 3
    assert len(ilk['kayitlar']) == 2
    assert len(ikinci['kayitlar']) == 1
    assert ikinci['kayitlar'][0]['baslik'] == 'Veritabanı Sistemleri'


def test_kitap_detayinda_fiziksel_nushalar(client):
    liste = client.get('/kitaplar', params={'kategori': 'Bilgisayar Bilimleri'}).json()['kayitlar']
    kitap = next(kitap for kitap in liste if kitap['baslik'] == 'Veritabanı Sistemleri')
    cevap = client.get(f"/kitaplar/{kitap['id']}")
    assert cevap.status_code == 200
    detay = cevap.json()
    assert detay['raftakiNushaSayisi'] == 1
    assert detay['toplamNushaSayisi'] == 2
    assert [(n['barkod'], n['durum']) for n in detay['nushalar']] == [
        ('K-009-01', 'rafta'), ('K-009-02', 'oduncte'),
    ]


def test_kategori_uc_noktasi_tekrarsiz(client):
    cevap = client.get('/kitaplar/kategoriler')
    assert cevap.status_code == 200
    assert cevap.json() == ['Bilgisayar Bilimleri', 'Bilim', 'Edebiyat', 'Matematik', 'Tarih']


def test_eslesmeyen_kategori_bos_liste(client):
    cevap = client.get('/kitaplar', params={'kategori': 'Mimarlık'})
    assert cevap.status_code == 200
    assert cevap.json()['kayitlar'] == []
    assert cevap.json()['toplam'] == 0


@pytest.mark.parametrize('parametre', [{'sayfa': 0}, {'boyut': 101}])
def test_gecersiz_sayfalama_422(client, parametre):
    assert client.get('/kitaplar', params=parametre).status_code == 422


def test_var_olmayan_kitap_404(client):
    assert client.get('/kitaplar/10000').status_code == 404


def test_sqlite_kimlik_siniri_422(client):
    assert client.get(f'/kitaplar/{2**63}').status_code == 422


def test_turkce_baslik_ve_yazar_aramasi(client):
    for metin in ('istatisti', 'seda özdemir'):
        cevap = client.get('/kitaplar', params={'q': metin})
        assert cevap.status_code == 200
        assert [k['baslik'] for k in cevap.json()['kayitlar']] == ['İstatistiğe İlk Adım']


def test_arama_filtre_sayfalama_ve_toplam(client):
    params = {'q': 'a', 'kategori': 'Bilgisayar Bilimleri', 'boyut': 2}
    ilk = client.get('/kitaplar', params=params).json()
    son = client.get('/kitaplar', params={**params, 'sayfa': 2}).json()
    assert ilk['toplam'] == son['toplam'] == 3
    assert len(ilk['kayitlar']) == 2 and len(son['kayitlar']) == 1


@pytest.mark.parametrize('metin', ['%', '_'])
def test_arama_jokerleri_duz_metin_sayar(client, metin):
    assert client.get('/kitaplar', params={'q': metin}).json()['toplam'] == 0


def test_arama_uzunluk_siniri_422(client):
    assert client.get('/kitaplar', params={'q': 'a' * 151}).status_code == 422


def test_tohum_tekrarinda_kayitlar_cogalmaz(motor):
    with Session(motor) as db, db.begin():
        ilk_nusha_sayisi = db.scalar(select(func.count()).select_from(Nusha))
        tohum_verisi_ekle(db)
        assert db.scalar(select(func.count()).select_from(Kitap)) == 9
        assert db.scalar(select(func.count()).select_from(Nusha)) == ilk_nusha_sayisi
