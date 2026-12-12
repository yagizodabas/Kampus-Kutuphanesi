from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.bagimliliklar import YolKimligi, kutuphaneci_gerekli, uye_gerekli
from app.modeller import OduncCikti, OduncGirdi
from app.orm_modeller import Kullanici, Nusha, Odunc
from app.veritabani import get_db, yazma_islemi_baslat


router = APIRouter(prefix='/oduncler', tags=['Ödünçler'])
kutuphane_yetkisi = [Depends(kutuphaneci_gerekli)]


def odunc_sorgusu():
    return select(Odunc).options(joinedload(Odunc.nusha).joinedload(Nusha.kitap), joinedload(Odunc.kullanici)).order_by(Odunc.id.desc())


@router.get('', response_model=list[OduncCikti], dependencies=kutuphane_yetkisi)
def oduncleri_listele(db: Annotated[Session, Depends(get_db)], gecikmis: bool = False):
    sorgu = odunc_sorgusu()
    if gecikmis:
        sorgu = sorgu.where(Odunc.durum == 'aktif', Odunc.son_iade_tarihi < date.today())
    return list(db.scalars(sorgu))


@router.get('/benim', response_model=list[OduncCikti])
def benim_odunclerim(uye: Annotated[Kullanici, Depends(uye_gerekli)], db: Annotated[Session, Depends(get_db)]):
    return list(db.scalars(odunc_sorgusu().where(Odunc.kullanici_id == uye.id)))


@router.post('', response_model=OduncCikti, status_code=201, dependencies=kutuphane_yetkisi)
def odunc_ver(veri: OduncGirdi, db: Annotated[Session, Depends(get_db)]) -> OduncCikti:
    yazma_islemi_baslat(db)
    # Auth aynı Session'ı kullanır. Ödünç alacak hesabı kilitten sonra yeniden oku.
    uye = db.get(Kullanici, veri.kullanici_id, populate_existing=True)
    if uye is None or uye.rol != 'uye':
        raise HTTPException(404, 'Üye bulunamadı.')
    nusha = db.get(Nusha, veri.nusha_id)
    if nusha is None:
        raise HTTPException(404, 'Nüsha bulunamadı.')
    if nusha.durum != 'rafta':
        raise HTTPException(409, 'Nüsha rafta değil.')
    aktif_sayi = db.scalar(select(func.count()).select_from(Odunc).where(Odunc.kullanici_id == uye.id, Odunc.durum == 'aktif'))
    if aktif_sayi >= 3:
        raise HTTPException(409, 'Üyenin zaten üç aktif ödüncü var.')
    odunc = Odunc.baslat(nusha, uye, date.today())
    db.add(odunc)
    try:
        db.flush()
    except IntegrityError as hata:
        db.rollback()
        raise HTTPException(409, 'Nüsha için zaten aktif bir ödünç var.') from hata
    sonuc = OduncCikti.model_validate(odunc)
    db.commit()
    return sonuc


@router.post('/{odunc_id}/iade', response_model=OduncCikti, dependencies=kutuphane_yetkisi)
def iade_al(odunc_id: YolKimligi, db: Annotated[Session, Depends(get_db)]) -> OduncCikti:
    yazma_islemi_baslat(db)
    odunc = db.get(Odunc, odunc_id)
    if odunc is None:
        raise HTTPException(404, 'Ödünç kaydı bulunamadı.')
    if odunc.durum != 'aktif':
        raise HTTPException(409, 'Bu nüsha zaten iade edilmiş.')
    odunc.durum = 'iade_edildi'
    odunc.iade_tarihi = date.today()
    odunc.nusha.durum = 'rafta'
    sonuc = OduncCikti.model_validate(odunc)
    db.commit()
    return sonuc
