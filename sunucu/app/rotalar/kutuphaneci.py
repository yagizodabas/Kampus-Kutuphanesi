from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bagimliliklar import kutuphaneci_gerekli
from app.modeller import KatalogOzeti, KullaniciCikti, NushaCikti
from app.orm_modeller import Kitap, Kullanici, Nusha
from app.veritabani import get_db


router = APIRouter(
    prefix='/kutuphaneci', tags=['Kütüphaneci'], dependencies=[Depends(kutuphaneci_gerekli)],
)


@router.get('/ozet', response_model=KatalogOzeti)
def katalog_ozeti(db: Annotated[Session, Depends(get_db)]) -> KatalogOzeti:
    kitap_sayisi = db.scalar(select(func.count()).select_from(Kitap)) or 0
    durumlar = {durum: toplam for durum, toplam in db.execute(select(Nusha.durum, func.count()).group_by(Nusha.durum))}
    return KatalogOzeti(
        kitap_sayisi=kitap_sayisi, rafta=durumlar.get('rafta', 0),
        oduncte=durumlar.get('oduncte', 0), kayip=durumlar.get('kayip', 0),
    )


@router.get('/uye', response_model=KullaniciCikti)
def uye_bul(db: Annotated[Session, Depends(get_db)], ad: Annotated[str, Query(min_length=3, max_length=40)]):
    uye = db.scalar(select(Kullanici).where(Kullanici.kullanici_adi == ad.lower(), Kullanici.rol == 'uye'))
    if uye is None:
        raise HTTPException(404, 'Bu kullanıcı adıyla bir üye bulunamadı.')
    return uye


@router.get('/nusha', response_model=NushaCikti)
def nusha_bul(db: Annotated[Session, Depends(get_db)], barkod: Annotated[str, Query(min_length=1, max_length=40)]):
    nusha = db.scalar(select(Nusha).where(Nusha.barkod == barkod))
    if nusha is None:
        raise HTTPException(404, 'Bu barkodla bir nüsha bulunamadı.')
    return nusha
