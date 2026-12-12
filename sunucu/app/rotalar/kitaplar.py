from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.bagimliliklar import YolKimligi, kutuphaneci_gerekli
from app.modeller import KitapCikti, KitapDetayCikti, KitapGirdi, KitapOlustur, KitapSayfasi, NushaCikti, NushaGirdi, NushaGuncelle
from app.orm_modeller import Kitap, Nusha, Odunc, Rezervasyon
from app.veritabani import get_db, turkce_kucuk_harf, yazma_islemi_baslat


router = APIRouter(prefix='/kitaplar', tags=['Kitaplar'])
nusha_router = APIRouter(prefix='/nushalar', tags=['Nüshalar'], dependencies=[Depends(kutuphaneci_gerekli)])
yonetim = [Depends(kutuphaneci_gerekli)]


@router.get('', response_model=KitapSayfasi)
def kitaplari_listele(
    db: Annotated[Session, Depends(get_db)],
    kategori: Annotated[str | None, Query(min_length=1, max_length=80)] = None,
    q: Annotated[str | None, Query(max_length=150)] = None,
    sayfa: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    boyut: Annotated[int, Query(ge=1, le=100)] = 6,
) -> KitapSayfasi:
    kosullar = []
    if kategori is not None:
        kosullar.append(Kitap.kategori == kategori)
    if q and (aranan := turkce_kucuk_harf(q.strip())):
        kosullar.append(or_(
            func.turkce_kucuk_harf(Kitap.baslik).contains(aranan, autoescape=True),
            func.turkce_kucuk_harf(Kitap.yazar).contains(aranan, autoescape=True),
        ))

    kitaplar = db.scalars(
        select(Kitap).where(*kosullar).options(selectinload(Kitap.nushalar))
        .order_by(Kitap.baslik, Kitap.id)
        .offset((sayfa - 1) * boyut)
        .limit(boyut)
    )
    return KitapSayfasi(
        kayitlar=[KitapCikti.model_validate(kitap) for kitap in kitaplar],
        toplam=db.scalar(select(func.count()).select_from(Kitap).where(*kosullar)) or 0,
        sayfa=sayfa,
        boyut=boyut,
    )


@router.get('/kategoriler', response_model=list[str])
def kategorileri_listele(db: Annotated[Session, Depends(get_db)]) -> list[str]:
    return list(db.scalars(select(Kitap.kategori).distinct().order_by(Kitap.kategori)))


def kitap_getir(db: Session, kitap_id: int) -> Kitap:
    kitap = db.get(Kitap, kitap_id, options=[selectinload(Kitap.nushalar)])
    if kitap is None:
        raise HTTPException(status_code=404, detail='Kitap bulunamadı.')
    return kitap


def isbn_denetle(db: Session, isbn: str, kitap_id: int | None = None) -> None:
    bulunan = db.scalar(select(Kitap.id).where(Kitap.isbn == isbn))
    if bulunan is not None and bulunan != kitap_id:
        raise HTTPException(409, 'Bu ISBN ile kayıtlı bir kitap var.')


def barkod_denetle(db: Session, barkod: str, nusha_id: int | None = None) -> None:
    bulunan = db.scalar(select(Nusha.id).where(Nusha.barkod == barkod))
    if bulunan is not None and bulunan != nusha_id:
        raise HTTPException(409, 'Bu barkod başka bir nüshaya ait.')


def nusha_getir(db: Session, nusha_id: int) -> Nusha:
    nusha = db.get(Nusha, nusha_id)
    if nusha is None:
        raise HTTPException(404, 'Nüsha bulunamadı.')
    return nusha


@router.get('/{kitap_id}', response_model=KitapDetayCikti)
def kitap_detayi(kitap_id: YolKimligi, db: Annotated[Session, Depends(get_db)]) -> KitapDetayCikti:
    return KitapDetayCikti.model_validate(kitap_getir(db, kitap_id))


@router.post('', response_model=KitapDetayCikti, status_code=201, dependencies=yonetim)
def kitap_ekle(veri: KitapOlustur, db: Annotated[Session, Depends(get_db)]) -> KitapDetayCikti:
    yazma_islemi_baslat(db)
    isbn_denetle(db, veri.isbn)
    barkod_denetle(db, veri.ilk_nusha.barkod)
    kitap = Kitap(**veri.model_dump(exclude={'ilk_nusha'}), nushalar=[Nusha(**veri.ilk_nusha.model_dump())])
    db.add(kitap)
    db.flush()
    sonuc = KitapDetayCikti.model_validate(kitap)
    db.commit()
    return sonuc


@router.put('/{kitap_id}', response_model=KitapDetayCikti, dependencies=yonetim)
def kitap_duzenle(kitap_id: YolKimligi, veri: KitapGirdi, db: Annotated[Session, Depends(get_db)]) -> KitapDetayCikti:
    yazma_islemi_baslat(db)
    kitap = kitap_getir(db, kitap_id)
    isbn_denetle(db, veri.isbn, kitap.id)
    for alan, deger in veri.model_dump().items():
        setattr(kitap, alan, deger)
    sonuc = KitapDetayCikti.model_validate(kitap)
    db.commit()
    return sonuc


@router.delete('/{kitap_id}', status_code=204, dependencies=yonetim)
def kitap_sil(kitap_id: YolKimligi, db: Annotated[Session, Depends(get_db)]) -> None:
    yazma_islemi_baslat(db)
    kitap = kitap_getir(db, kitap_id)
    bagli_odunc = db.scalar(select(Odunc.id).join(Odunc.nusha).where(Nusha.kitap_id == kitap_id).limit(1))
    if bagli_odunc is not None or any(nusha.durum == 'oduncte' for nusha in kitap.nushalar):
        raise HTTPException(409, 'Ödünç kaydı bulunan kitap silinemez.')
    if db.scalar(select(Rezervasyon.id).where(Rezervasyon.kitap_id == kitap_id).limit(1)) is not None:
        raise HTTPException(409, 'Rezervasyon geçmişi bulunan kitap silinemez.')
    for nusha in kitap.nushalar:
        db.delete(nusha)
    db.delete(kitap)
    db.commit()


@router.post('/{kitap_id}/nushalar', response_model=NushaCikti, status_code=201, dependencies=yonetim)
def nusha_ekle(kitap_id: YolKimligi, veri: NushaGirdi, db: Annotated[Session, Depends(get_db)]) -> NushaCikti:
    yazma_islemi_baslat(db)
    kitap = kitap_getir(db, kitap_id)
    barkod_denetle(db, veri.barkod)
    nusha = Nusha(kitap=kitap, **veri.model_dump())
    db.add(nusha)
    db.flush()
    sonuc = NushaCikti.model_validate(nusha)
    db.commit()
    return sonuc


@nusha_router.patch('/{nusha_id}', response_model=NushaCikti)
def nusha_duzenle(nusha_id: YolKimligi, veri: NushaGuncelle, db: Annotated[Session, Depends(get_db)]) -> NushaCikti:
    yazma_islemi_baslat(db)
    nusha = nusha_getir(db, nusha_id)
    if veri.durum is not None and nusha.durum == 'oduncte':
        raise HTTPException(409, 'Ödünçteki nüshanın durumu iade işlemiyle değişir.')
    barkod_denetle(db, veri.barkod, nusha.id)
    nusha.barkod = veri.barkod
    if veri.durum is not None:
        nusha.durum = veri.durum
    sonuc = NushaCikti.model_validate(nusha)
    db.commit()
    return sonuc


@nusha_router.delete('/{nusha_id}', status_code=204)
def nusha_sil(nusha_id: YolKimligi, db: Annotated[Session, Depends(get_db)]) -> None:
    yazma_islemi_baslat(db)
    nusha = nusha_getir(db, nusha_id)
    if nusha.durum == 'oduncte' or db.scalar(select(Odunc.id).where(Odunc.nusha_id == nusha.id).limit(1)) is not None:
        raise HTTPException(409, 'Ödünç kaydı bulunan nüsha silinemez.')
    if nusha.kitap.toplam_nusha_sayisi == 1:
        raise HTTPException(409, 'Kitabın en az bir nüshası kalmalı. Kitabın tamamını katalogdan silebilirsiniz.')
    db.delete(nusha)
    db.commit()
