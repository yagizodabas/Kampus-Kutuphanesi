# Kampüs Kütüphanesi

IST4017 dönem projesinde ziyaretçiler başlık veya yazara göre arama yapar, kataloğu kategoriye göre süzer ve kitabın fiziksel nüshalarını inceler. Üyeler giriş yapıp kendi ödünçlerini görür ve rafta nüshası olmayan kitapları rezerve eder. Kütüphaneciler katalog ve nüshaları yönetir, ödünç verir, iade alır ve geciken kayıtları inceler. React istemcisi FastAPI ile konuşur, kayıtlar SQLite’ta saklanır.

## Yerel çalıştırma

Python 3.12, Node.js 24.13 veya üzeri ve npm gerekir. Proje kökünden iki ayrı terminal açın.

**Terminal 1 · Sunucu (PowerShell)**

```powershell
cd sunucu
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if (-not (Test-Path .env)) { .\.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; Path('.env').write_text('SECRET_KEY=' + secrets.token_urlsafe(48) + chr(10), encoding='utf-8')" }
.\.venv\Scripts\python.exe -m app.tohum
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

macOS ve Linux’ta `./.venv/bin/python` kullanın ve `sunucu/.env.example` dosyasını `.env` olarak kopyalayıp rastgele bir `SECRET_KEY` tanımlayın. Örnek kayıtları yeniden yüklemek mevcut kayıtları çoğaltmaz. Bu örnek kitaplar, nüsha durumları ve deneme hesapları yerel geliştirme içindir.

| Demo rolü | Kullanıcı adı | Şifre |
|---|---|---|
| Üye | `ornek.uye` | `UyeDemo-2026` |
| Gecikmiş ödüncü olan üye | `ornek.deniz` | `DenizDemo-2026` |
| Kütüphaneci | `ornek.kutuphaneci` | `KutuphaneDemo-2026` |

**Terminal 2 · İstemci**

```text
cd istemci
npm ci
npm run dev -- --strictPort
```

- [Katalog](http://localhost:5173)
- [API belgeleri](http://127.0.0.1:8000/docs)

İstemci API’yi varsayılan olarak `http://127.0.0.1:8000` üzerinden çağırır. Farklı bir API adresi için `istemci/.env.example` dosyasını `.env` olarak kopyalayıp `VITE_API_URL` değerini düzenleyin.

## API

| Yol | Cevap |
|---|---|
| `GET /kitaplar?kategori=Bilim&q=araştırma&sayfa=1&boyut=6` | Filtreli kitap listesi, toplam kayıt, sayfa ve sayfa boyutu |
| `GET /kitaplar/kategoriler` | Katalogdaki kategoriler |
| `GET /kitaplar/{kitap_id}` | Kitap bilgileri ve barkodlu nüsha listesi |
| `POST /auth/kayit` | JSON ile üye kaydı (`201`) |
| `POST /auth/token` | Form kodlu `username` ve `password` ile JWT |
| `GET /auth/ben` | Bearer token sahibinin kullanıcı bilgisi ve rolü |
| `GET /kutuphaneci/ozet` | Kütüphaneciye özel kitap ve nüsha sayıları |
| `POST /kitaplar` | Kitabı ilk nüshasıyla birlikte ekler (`201`) |
| `PUT` ve `DELETE /kitaplar/{kitap_id}` | Kitabı düzenler veya siler |
| `POST /kitaplar/{kitap_id}/nushalar` | Kitaba barkodlu nüsha ekler (`201`) |
| `PATCH` ve `DELETE /nushalar/{nusha_id}` | Barkodu veya raf durumunu değiştirir ya da nüshayı siler |
| `GET /kutuphaneci/uye?ad=…` ve `GET /kutuphaneci/nusha?barkod=…` | Ödünç formu için üye ve nüsha bulur |
| `GET /oduncler?gecikmis=true` | Geciken aktif ödünçler. Parametre yoksa ödünç geçmişi de görünür. |
| `POST /oduncler` | Nüshayı üyeye 14 günlüğüne verir (`201`) |
| `POST /oduncler/{odunc_id}/iade` | İade tarihini kaydeder ve nüshayı rafa döndürür (`200`) |
| `GET /oduncler/benim` | Üyenin kendi aktif ve iade edilmiş ödünçleri |
| `POST /rezervasyonlar` | Rafta nüshası kalmayan kitap için rezervasyon açar (`201`) |
| `GET /rezervasyonlar/benim` | Üyenin kendi rezervasyon geçmişi |
| `DELETE /rezervasyonlar/{id}` | Üye kendi rezervasyonunu iptal eder, kayıt geçmişte kalır (`204`) |

Yönetim işlemleri kütüphaneci rolü gerektirir. Ödünç ve iade sırasında kayıt ile nüsha durumu tek transaction içinde güncellenir. Bir nüshaya en çok bir aktif ödünç verilebilir ve üyenin aktif ödünç sınırı üçtür. Ödünç geçmişi bulunan kitap ve nüshalar geçmiş kayıtları korumak için silinemez.

Rafta bir nüsha varsa veya aynı üyenin o kitap için bekleyen rezervasyonu bulunuyorsa rezervasyon `409` döner. İptal denetimi kayıt sahibine göre yapılır. Üye başkasının rezervasyonunu iptal etmeye çalışırsa `403` döner.

## Doğrulama

`sunucu/` içinde `.\.venv\Scripts\python.exe -m pytest` çalıştırın. `istemci/` içinde `npx tsc --noEmit`, uygulama kaynakları için ayrıca `npx tsc --noEmit -p tsconfig.app.json` ve `npm run build` çalıştırın.

Tarayıcıda **Bilgisayar Bilimleri** kategorisini seçip **Veritabanı Sistemleri** kitabını açın. `K-009-01` rafta, `K-009-02` ödünçte görünür. Kataloğa döndüğünüzde kategori filtresi korunur.

**E4 metin aramasını denemek için** katalogda `istatisti` veya `seda özdemir` aratın. Her iki arama da **İstatistiğe İlk Adım** kitabını bulur. Arama, kategori ve sayfa numarası aynı URL’de taşınabilir.

Kütüphaneci hesabıyla giriş yaptıktan sonra paneli yenileyin. Oturum, sunucu tokenı doğruladığı sürece korunur. Üye hesabıyla doğrudan `/kutuphaneci` sayfasını açtığınızda erişim reddedilir.

Kütüphaneci panelinde **Ödünç ve iade** sekmesine gidin. `K-009-01` barkodunu ve `ornek.uye` kullanıcı adını girin. Aynı isteği tekrar gönderdiğinizde `409` döner. Kaydın yanından **İade al** dediğinizde geçmiş korunur ve nüsha rafa döner. **Yalnız gecikenler** filtresi, tohum verisindeki gecikmiş örneği gösterir.

Üye hesabıyla **Bilimsel Araştırma Yöntemleri** kitabını açıp rezervasyon yapın. **Hesabım → Rezervasyonlarım** bölümünde işlemi iptal edin. Gecikmiş ödünç görünümü için `ornek.deniz` hesabıyla **Hesabım** ekranını açın.

## Teslim hazırlığı

Sunumda bir üyeyle rezervasyon oluşturup iptal edin, kütüphaneciyle bir nüshayı ödünç verip iade edin ve API test çıktısını gösterin.

## Bilinen kapsam sınırları

Canlı rezervasyon bildirimi (E1), Docker Compose paketlemesi (E2), giriş hız sınırlama ve güvenlik başlıkları paketi (E3) ve ödünç süresi uzatma (E5) bu sürümde yer almıyor. Bekleyen rezervasyonlar üye hesabında listelenir. Uygulama ve deneme hesapları yerel geliştirme için hazırlanmıştır.
