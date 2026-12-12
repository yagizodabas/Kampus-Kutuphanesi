from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.rotalar import auth, kutuphaneci, oduncler, rezervasyonlar
from app.rotalar.kitaplar import nusha_router, router as kitaplar_router
from app.veritabani import Base, engine


@asynccontextmanager
async def yasam_dongusu(_app: FastAPI):
    Base.metadata.create_all(engine)
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(title='Kampüs Kütüphanesi API', version='0.4.0', lifespan=yasam_dongusu)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'],
    allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
    allow_headers=['Authorization', 'Content-Type'],
)
app.include_router(kitaplar_router)
app.include_router(nusha_router)
app.include_router(auth.router)
app.include_router(kutuphaneci.router)
app.include_router(oduncler.router)
app.include_router(rezervasyonlar.router)


@app.exception_handler(RequestValidationError)
async def dogrulama_hatasi(_request, exc: RequestValidationError) -> JSONResponse:
    # Girdi değeri, kayıt ve giriş formlarında şifre içerebilir.
    hatalar = [
        {'loc': hata['loc'], 'msg': hata['msg'], 'type': hata['type']}
        for hata in exc.errors()
    ]
    return JSONResponse(status_code=422, content={'detail': hatalar})
