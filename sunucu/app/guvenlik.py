from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.ayarlar import Ayarlar


def sifre_ozetle(sifre: str) -> str:
    return bcrypt.hashpw(sifre.encode('utf-8'), bcrypt.gensalt()).decode('ascii')


def sifre_dogrula(sifre: str, ozet: str) -> bool:
    ham = sifre.encode('utf-8')
    return len(ham) <= 72 and bcrypt.checkpw(ham, ozet.encode('ascii'))


def token_uret(kullanici_id: int, ayarlar: Ayarlar) -> str:
    simdi = datetime.now(UTC)
    return jwt.encode(
        {'sub': str(kullanici_id), 'iat': simdi, 'exp': simdi + timedelta(minutes=ayarlar.access_token_expire_minutes)},
        ayarlar.secret_key.get_secret_value(),
        algorithm='HS256',
    )


def token_kullanici_id(token: str, ayarlar: Ayarlar) -> int:
    claims = jwt.decode(
        token, ayarlar.secret_key.get_secret_value(), algorithms=['HS256'], options={'require': ['sub', 'exp']},
    )
    return int(claims['sub'])
