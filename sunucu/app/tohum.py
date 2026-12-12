from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.guvenlik import sifre_ozetle
from app.orm_modeller import Kitap, Kullanici, Nusha, Odunc
from app.veritabani import Base, SessionLocal, engine


ORNEKLER = (
    ('Algoritmalar ve Veri Yapıları', 'Aslı Aydın', 2022, 'Bilgisayar Bilimleri', ('rafta', 'rafta')),
    ('Anadolu Kentlerinin Tarihi', 'Mert Kaya', 2019, 'Tarih', ('rafta', 'kayip')),
    ('Bilimsel Araştırma Yöntemleri', 'Elif Arslan', 2021, 'Bilim', ('oduncte', 'oduncte')),
    ('Çağdaş Türk Öyküsü', 'Deniz Keskin', 2020, 'Edebiyat', ('rafta',)),
    ('Doğanın Matematiği', 'Ece Aksoy', 2023, 'Bilim', ('rafta', 'oduncte')),
    ('İstatistiğe İlk Adım', 'Seda Özdemir', 2024, 'Matematik', ('oduncte',)),
    ('Karadeniz Araştırmaları', 'Selin Koç', 2018, 'Tarih', ('rafta',)),
    ('Modern Web Programlama', 'Can Demir', 2025, 'Bilgisayar Bilimleri', ('rafta', 'oduncte')),
    ('Veritabanı Sistemleri', 'Defne Yılmaz', 2024, 'Bilgisayar Bilimleri', ('rafta', 'oduncte')),
)


def tohum_verisi_ekle(db: Session) -> None:
    for sira, (baslik, yazar, yayin_yili, kategori, durumlar) in enumerate(ORNEKLER, 1):
        isbn_baslangici = f'978605000{sira:03d}'
        agirlikli_toplam = sum(int(rakam) * (1 if i % 2 == 0 else 3) for i, rakam in enumerate(isbn_baslangici))
        isbn = f'{isbn_baslangici}{-agirlikli_toplam % 10}'
        db.execute(
            insert(Kitap)
            .values(baslik=baslik, yazar=yazar, yayin_yili=yayin_yili, kategori=kategori, isbn=isbn)
            .on_conflict_do_nothing(index_elements=[Kitap.isbn])
        )
        kitap_id = db.scalars(select(Kitap.id).where(Kitap.isbn == isbn)).one()
        db.execute(
            insert(Nusha).on_conflict_do_nothing(index_elements=[Nusha.barkod]),
            [dict(kitap_id=kitap_id, barkod=f'K-{sira:03d}-{no:02d}', durum=durum)
             for no, durum in enumerate(durumlar, 1)],
        )


def deneme_hesaplarini_ekle(db: Session) -> None:
    hesaplar = (
        ('ornek.uye', 'UyeDemo-2026', 'uye'),
        ('ornek.kutuphaneci', 'KutuphaneDemo-2026', 'kutuphaneci'),
        ('ornek.deniz', 'DenizDemo-2026', 'uye'),
        ('ornek.ayse', 'AyseDemo-2026', 'uye'),
    )
    for ad, sifre, rol in hesaplar:
        if db.scalar(select(Kullanici.id).where(Kullanici.kullanici_adi == ad)) is None:
            db.execute(
                insert(Kullanici)
                .values(kullanici_adi=ad, sifre_ozeti=sifre_ozetle(sifre), rol=rol)
                .on_conflict_do_nothing(index_elements=[Kullanici.kullanici_adi])
            )


def deneme_odunclerini_ekle(db: Session) -> None:
    barkodlar = [
        f'K-{sira:03d}-{no:02d}'
        for sira, (_, _, _, _, durumlar) in enumerate(ORNEKLER, 1)
        for no, durum in enumerate(durumlar, 1) if durum == 'oduncte'
    ]
    uyeler = [db.scalar(select(Kullanici).where(Kullanici.kullanici_adi == ad, Kullanici.rol == 'uye'))
              for ad in ('ornek.deniz', 'ornek.ayse')]
    for sira, barkod in enumerate(barkodlar):
        nusha = db.scalar(select(Nusha).where(Nusha.barkod == barkod))
        uye = uyeler[sira // 3]
        if nusha is None or uye is None or nusha.durum != 'oduncte':
            continue
        aktif = db.scalar(select(Odunc.id).where(Odunc.nusha_id == nusha.id, Odunc.durum == 'aktif'))
        if aktif is None:
            db.add(Odunc.baslat(nusha, uye, date.today() - timedelta(days=18 if sira == 0 else 4)))


if __name__ == '__main__':
    Base.metadata.create_all(engine)
    try:
        with SessionLocal.begin() as db:
            tohum_verisi_ekle(db)
            deneme_hesaplarini_ekle(db)
            deneme_odunclerini_ekle(db)
    finally:
        engine.dispose()
    print(f'{len(ORNEKLER)} kitap kontrol edildi.')
