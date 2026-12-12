from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.ayarlar import Ayarlar, get_ayarlar
from app.bagimliliklar import mevcut_kullanici
from app.guvenlik import sifre_dogrula, sifre_ozetle, token_uret
from app.modeller import KullaniciCikti, KullaniciKayit, TokenCikti
from app.orm_modeller import Kullanici
from app.veritabani import get_db


router = APIRouter(prefix='/auth', tags=['Oturum'])
# Olmayan hesapta da bcrypt denetimi yapmak, iki yanlış girişin süresini benzer tutar.
ORNEK_OZET = sifre_ozetle('sadece-zamanlama-icin')


@router.post('/kayit', response_model=KullaniciCikti, status_code=201)
def kayit(veri: KullaniciKayit, db: Annotated[Session, Depends(get_db)]) -> KullaniciCikti:
    yeni = db.scalars(
        insert(Kullanici)
        .values(kullanici_adi=veri.kullanici_adi.lower(), sifre_ozeti=sifre_ozetle(veri.sifre), rol='uye')
        .on_conflict_do_nothing(index_elements=[Kullanici.kullanici_adi])
        .returning(Kullanici)
    ).one_or_none()
    if yeni is None:
        raise HTTPException(status_code=409, detail='Bu kullanıcı adı zaten kullanılıyor.')
    sonuc = KullaniciCikti.model_validate(yeni)
    db.commit()
    return sonuc


@router.post('/token', response_model=TokenCikti)
def giris(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
    ayarlar: Annotated[Ayarlar, Depends(get_ayarlar)],
) -> TokenCikti:
    kullanici = db.scalar(select(Kullanici).where(Kullanici.kullanici_adi == form.username.lower()))
    gecerli = sifre_dogrula(form.password, kullanici.sifre_ozeti if kullanici else ORNEK_OZET)
    if not gecerli or kullanici is None:
        raise HTTPException(status_code=401, detail='Kullanıcı adı veya şifre hatalı.', headers={'WWW-Authenticate': 'Bearer'})
    return TokenCikti(access_token=token_uret(kullanici.id, ayarlar))


@router.get('/ben', response_model=KullaniciCikti)
def ben(kullanici: Annotated[Kullanici, Depends(mevcut_kullanici)]) -> Kullanici:
    return kullanici
