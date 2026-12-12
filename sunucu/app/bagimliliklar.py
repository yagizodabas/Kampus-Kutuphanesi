from typing import Annotated

from fastapi import Depends, HTTPException, Path
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.ayarlar import Ayarlar, get_ayarlar
from app.guvenlik import token_kullanici_id
from app.modeller import SQLITE_KIMLIK_UST_SINIRI
from app.orm_modeller import Kullanici
from app.veritabani import get_db


oauth2 = OAuth2PasswordBearer(tokenUrl='auth/token')
YolKimligi = Annotated[int, Path(gt=0, le=SQLITE_KIMLIK_UST_SINIRI)]


def mevcut_kullanici(
    token: Annotated[str, Depends(oauth2)],
    db: Annotated[Session, Depends(get_db)],
    ayarlar: Annotated[Ayarlar, Depends(get_ayarlar)],
) -> Kullanici:
    hata = HTTPException(status_code=401, detail='Oturum geçersiz veya süresi doldu.', headers={'WWW-Authenticate': 'Bearer'})
    try:
        kullanici_id = token_kullanici_id(token, ayarlar)
    except (InvalidTokenError, ValueError) as neden:
        raise hata from neden
    if not 0 < kullanici_id <= SQLITE_KIMLIK_UST_SINIRI:
        raise hata

    kullanici = db.get(Kullanici, kullanici_id)
    if kullanici is None:
        raise hata
    return kullanici


def kutuphaneci_gerekli(kullanici: Annotated[Kullanici, Depends(mevcut_kullanici)]) -> Kullanici:
    if kullanici.rol != 'kutuphaneci':
        raise HTTPException(status_code=403, detail='Bu işlem için kütüphaneci yetkisi gerekir.')
    return kullanici


def uye_gerekli(kullanici: Annotated[Kullanici, Depends(mevcut_kullanici)]) -> Kullanici:
    if kullanici.rol != 'uye':
        raise HTTPException(status_code=403, detail='Bu işlem için üye hesabı gerekir.')
    return kullanici
