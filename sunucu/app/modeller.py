from typing import Annotated, Literal
from datetime import UTC, date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


SQLITE_KIMLIK_UST_SINIRI = 2**63 - 1
Kimlik = Annotated[int, Field(gt=0, le=SQLITE_KIMLIK_UST_SINIRI)]


class CiktiModeli(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class KullaniciKayit(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra='forbid', hide_input_in_errors=True)

    kullanici_adi: str = Field(min_length=3, max_length=40, pattern=r'^[a-zA-Z0-9_.-]+$')
    sifre: str = Field(min_length=8, max_length=72)

    @field_validator('sifre')
    @classmethod
    def bcrypt_uzunlugunu_denetle(cls, sifre: str) -> str:
        if len(sifre.encode('utf-8')) > 72:
            raise ValueError('Şifre UTF-8 kodlamasında 72 baytı aşamaz.')
        return sifre


class KullaniciCikti(CiktiModeli):
    id: int
    kullanici_adi: str
    rol: Literal['uye', 'kutuphaneci']


class TokenCikti(BaseModel):
    access_token: str
    token_type: Literal['bearer'] = 'bearer'


class KatalogOzeti(CiktiModeli):
    kitap_sayisi: int
    rafta: int
    oduncte: int
    kayip: int


class YonetimGirdisi(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, str_strip_whitespace=True, extra='forbid')


class KitapGirdi(YonetimGirdisi):
    baslik: str = Field(min_length=1, max_length=150)
    yazar: str = Field(min_length=1, max_length=120)
    isbn: str = Field(pattern=r'^(?:[0-9]{13}|[0-9]{9}[0-9X])$')
    yayin_yili: int = Field(ge=1, le=9999)
    kategori: str = Field(min_length=1, max_length=80)


class NushaGirdi(YonetimGirdisi):
    barkod: str = Field(min_length=1, max_length=40)
    durum: Literal['rafta', 'kayip'] = 'rafta'


class NushaGuncelle(YonetimGirdisi):
    barkod: str = Field(min_length=1, max_length=40)
    durum: Literal['rafta', 'kayip'] | None = None


class KitapOlustur(KitapGirdi):
    ilk_nusha: NushaGirdi


class OduncGirdi(YonetimGirdisi):
    nusha_id: Kimlik
    kullanici_id: Kimlik


class OduncCikti(CiktiModeli):
    id: int
    kitap_basligi: str
    barkod: str
    kullanici_adi: str
    alis_tarihi: date
    son_iade_tarihi: date
    iade_tarihi: date | None
    durum: Literal['aktif', 'iade_edildi']
    gecikmis: bool


class RezervasyonGirdi(YonetimGirdisi):
    kitap_id: Kimlik


class RezervasyonCikti(CiktiModeli):
    id: int
    kitap_id: int
    kitap_basligi: str
    olusturma_zamani: datetime
    durum: Literal['bekliyor', 'iptal']

    @field_validator('olusturma_zamani')
    @classmethod
    def utc_olarak_goster(cls, zaman: datetime) -> datetime:
        return zaman.replace(tzinfo=UTC) if zaman.tzinfo is None else zaman.astimezone(UTC)


class NushaCikti(CiktiModeli):
    id: int
    barkod: str
    durum: Literal['rafta', 'oduncte', 'kayip']


class KitapCikti(CiktiModeli):
    id: int
    baslik: str
    yazar: str
    isbn: str
    yayin_yili: int
    kategori: str
    raftaki_nusha_sayisi: int
    toplam_nusha_sayisi: int


class KitapDetayCikti(KitapCikti):
    nushalar: list[NushaCikti]


class KitapSayfasi(CiktiModeli):
    kayitlar: list[KitapCikti]
    toplam: int
    sayfa: int
    boyut: int
