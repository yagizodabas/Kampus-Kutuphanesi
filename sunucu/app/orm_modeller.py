from datetime import date, datetime, timedelta

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class Kullanici(Base):
    __tablename__ = 'kullanicilar'
    __table_args__ = (
        CheckConstraint("rol IN ('uye', 'kutuphaneci')", name='ck_kullanici_rol'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(String(40), unique=True)
    sifre_ozeti: Mapped[str] = mapped_column(String(60))
    rol: Mapped[str] = mapped_column(String(15), default='uye')


class Kitap(Base):
    __tablename__ = 'kitaplar'

    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str] = mapped_column(String(150))
    yazar: Mapped[str] = mapped_column(String(120))
    isbn: Mapped[str] = mapped_column(String(13), unique=True)
    yayin_yili: Mapped[int]
    kategori: Mapped[str] = mapped_column(String(80), index=True)

    nushalar: Mapped[list['Nusha']] = relationship(back_populates='kitap', order_by='Nusha.barkod')

    @property
    def raftaki_nusha_sayisi(self) -> int:
        return sum(nusha.durum == 'rafta' for nusha in self.nushalar)

    @property
    def toplam_nusha_sayisi(self) -> int:
        return len(self.nushalar)


class Nusha(Base):
    __tablename__ = 'nushalar'
    __table_args__ = (
        CheckConstraint("durum IN ('rafta', 'oduncte', 'kayip')", name='ck_nusha_durum'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey('kitaplar.id'), index=True)
    barkod: Mapped[str] = mapped_column(String(40), unique=True)
    durum: Mapped[str] = mapped_column(String(10), default='rafta')

    kitap: Mapped[Kitap] = relationship(back_populates='nushalar')


class Odunc(Base):
    __tablename__ = 'oduncler'
    __table_args__ = (
        Index('uq_nusha_aktif_odunc', 'nusha_id', unique=True, sqlite_where=text("durum = 'aktif'")),
        CheckConstraint(
            "(durum = 'aktif' AND iade_tarihi IS NULL) OR (durum = 'iade_edildi' AND iade_tarihi IS NOT NULL)",
            name='ck_odunc_durum_iade',
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey('nushalar.id'), index=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey('kullanicilar.id'), index=True)
    alis_tarihi: Mapped[date]
    son_iade_tarihi: Mapped[date]
    iade_tarihi: Mapped[date | None]
    durum: Mapped[str] = mapped_column(String(15), default='aktif')

    nusha: Mapped[Nusha] = relationship()
    kullanici: Mapped[Kullanici] = relationship()

    @classmethod
    def baslat(cls, nusha: Nusha, uye: Kullanici, bugun: date) -> 'Odunc':
        nusha.durum = 'oduncte'
        return cls(nusha=nusha, kullanici=uye, alis_tarihi=bugun, son_iade_tarihi=bugun + timedelta(days=14))

    @property
    def kitap_basligi(self) -> str:
        return self.nusha.kitap.baslik

    @property
    def barkod(self) -> str:
        return self.nusha.barkod

    @property
    def kullanici_adi(self) -> str:
        return self.kullanici.kullanici_adi

    @property
    def gecikmis(self) -> bool:
        return self.durum == 'aktif' and self.son_iade_tarihi < date.today()


class Rezervasyon(Base):
    __tablename__ = 'rezervasyonlar'
    __table_args__ = (
        Index('uq_aktif_rezervasyon', 'kitap_id', 'kullanici_id', unique=True, sqlite_where=text("durum = 'bekliyor'")),
        CheckConstraint("durum IN ('bekliyor', 'iptal')", name='ck_rezervasyon_durum'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey('kitaplar.id'), index=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey('kullanicilar.id'), index=True)
    olusturma_zamani: Mapped[datetime]
    durum: Mapped[str] = mapped_column(String(12), default='bekliyor')

    kitap: Mapped[Kitap] = relationship()

    @property
    def kitap_basligi(self) -> str:
        return self.kitap.baslik
