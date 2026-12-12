from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.bagimliliklar import YolKimligi, uye_gerekli
from app.modeller import RezervasyonCikti, RezervasyonGirdi
from app.orm_modeller import Kitap, Kullanici, Nusha, Rezervasyon
from app.veritabani import get_db, yazma_islemi_baslat


router = APIRouter(prefix='/rezervasyonlar', tags=['Rezervasyonlar'])


@router.get('/benim', response_model=list[RezervasyonCikti])
def benim_rezervasyonlarim(uye: Annotated[Kullanici, Depends(uye_gerekli)], db: Annotated[Session, Depends(get_db)]):
    return list(db.scalars(
        select(Rezervasyon).options(joinedload(Rezervasyon.kitap))
        .where(Rezervasyon.kullanici_id == uye.id).order_by(Rezervasyon.id.desc())
    ))


@router.post('', response_model=RezervasyonCikti, status_code=201)
def rezervasyon_yap(veri: RezervasyonGirdi, uye: Annotated[Kullanici, Depends(uye_gerekli)], db: Annotated[Session, Depends(get_db)]) -> RezervasyonCikti:
    yazma_islemi_baslat(db)
    kitap = db.get(Kitap, veri.kitap_id)
    if kitap is None:
        raise HTTPException(404, 'Kitap bulunamadı.')
    rafta = db.scalar(select(Nusha.id).where(Nusha.kitap_id == kitap.id, Nusha.durum == 'rafta').limit(1))
    if rafta is not None:
        raise HTTPException(409, 'Bu kitabın rafta nüshası var.')
    aktif = db.scalar(select(Rezervasyon.id).where(
        Rezervasyon.kitap_id == kitap.id, Rezervasyon.kullanici_id == uye.id, Rezervasyon.durum == 'bekliyor',
    ))
    cakisiyor = 'Bu kitap için zaten bekleyen bir rezervasyonunuz var.'
    if aktif is not None:
        raise HTTPException(409, cakisiyor)
    # SQLite tarih alanı offset saklamadığından UTC değerini dönüşte tekrar işaretliyoruz.
    rezervasyon = Rezervasyon(kitap=kitap, kullanici_id=uye.id, olusturma_zamani=datetime.now(UTC).replace(tzinfo=None))
    db.add(rezervasyon)
    try:
        db.flush()
    except IntegrityError as hata:
        db.rollback()
        raise HTTPException(409, cakisiyor) from hata
    sonuc = RezervasyonCikti.model_validate(rezervasyon)
    db.commit()
    return sonuc


@router.delete('/{rezervasyon_id}', status_code=204)
def iptal_et(rezervasyon_id: YolKimligi, uye: Annotated[Kullanici, Depends(uye_gerekli)], db: Annotated[Session, Depends(get_db)]) -> None:
    yazma_islemi_baslat(db)
    rezervasyon = db.get(Rezervasyon, rezervasyon_id)
    if rezervasyon is None:
        raise HTTPException(404, 'Rezervasyon bulunamadı.')
    if rezervasyon.kullanici_id != uye.id:
        raise HTTPException(403, 'Yalnızca kendi rezervasyonunuzu iptal edebilirsiniz.')
    rezervasyon.durum = 'iptal'
    db.commit()
