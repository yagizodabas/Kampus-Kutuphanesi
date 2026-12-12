import { useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import { KitapGorseli } from '../bilesenler/KitapGorseli';
import { useVeri } from '../hooks/useVeri';
import type { KitapSayfasi } from '../tipler';

const SAYFA_BOYUTU = 6;

function katalogParametreleri(kategori: string, sayfa: number, arama: string) {
  const parametreler = new URLSearchParams();
  if (kategori) parametreler.set('kategori', kategori);
  if (arama) parametreler.set('q', arama);
  if (sayfa > 1) parametreler.set('sayfa', String(sayfa));
  return parametreler;
}

export function KatalogSayfasi() {
  const [parametreler, setParametreler] = useSearchParams();
  const kategori = parametreler.get('kategori') ?? '';
  const arama = parametreler.get('q') ?? '';
  const adresSayfasi = Number(parametreler.get('sayfa') ?? '1');
  const sayfa = Number.isInteger(adresSayfasi) && adresSayfasi >= 1 && adresSayfasi <= 1_000_000 ? adresSayfasi : 1;

  const sorgu = katalogParametreleri(kategori, sayfa, arama);
  sorgu.set('boyut', String(SAYFA_BOYUTU));
  const katalog = useVeri<KitapSayfasi>(`/kitaplar?${sorgu}`);
  const kategoriler = useVeri<string[]>('/kitaplar/kategoriler');
  const veri = katalog.durum === 'basarili' ? katalog.veri : null;
  const kayitlar = veri?.kayitlar ?? [];
  const sayfaSayisi = Math.ceil((veri?.toplam ?? 0) / SAYFA_BOYUTU);
  const onceki = Math.max(1, Math.min(sayfa - 1, sayfaSayisi));

  return (
    <>
      <section className="katalog-baslik" aria-labelledby="katalog-basligi">
        <div>
          <h1 id="katalog-basligi">Kitap kataloğu</h1>
          <p>Kitapları keşfet, raftaki nüshaları kontrol et.</p>
        </div>
        <div className="raf-cizimi" aria-hidden="true"><i /><i /><i /><i /><i /><i /></div>
      </section>

      <div className="arac-cubugu">
        <p role="status">
          {veri && <><strong>{veri.toplam}</strong> kitap{kategori && <> · {kategori}</>}{arama && <> · “{arama}”</>}</>}
        </p>
        <div className="katalog-kontrolleri">
          <KatalogAramasi key={arama} arama={arama} gonder={(metin) => setParametreler(katalogParametreleri(kategori, 1, metin))} />
          <div className="filtre">
            <label htmlFor="kategori">Kategori</label>
            <select id="kategori" value={kategori} disabled={kategoriler.durum !== 'basarili'}
              onChange={(olay) => setParametreler(katalogParametreleri(olay.target.value, 1, arama))}>
              <option value="">Tüm kategoriler</option>
              {kategori && (kategoriler.durum !== 'basarili' || !kategoriler.veri.includes(kategori)) && <option>{kategori}</option>}
              {kategoriler.durum === 'basarili' && kategoriler.veri.map((ad) => <option key={ad}>{ad}</option>)}
            </select>
          </div>
        </div>
      </div>
      {kategoriler.durum === 'hata' && <p role="alert">Kategoriler yüklenemedi.</p>}
      {katalog.durum === 'yukleniyor' && <p className="mesaj" role="status">Kitaplar yükleniyor…</p>}
      {katalog.durum === 'hata' && <p className="mesaj" role="alert">Katalog yüklenemedi. API bağlantısını kontrol edip sayfayı yenileyin.</p>}
      {veri && kayitlar.length === 0 && (
        <section className="mesaj">
          <h2>{veri.toplam === 0 ? 'Kitap bulunamadı' : 'Bu sayfada kitap yok'}</h2>
          <Link to={veri.toplam === 0 ? '/' : `/?${katalogParametreleri(kategori, 1, arama)}`}>{veri.toplam === 0 ? 'Tüm kitapları göster' : 'İlk sayfaya dön'}</Link>
        </section>
      )}
      {kayitlar.length > 0 && (
        <ul className="kitap-listesi">
          {kayitlar.map((kitap) => (
            <li key={kitap.id} className="kitap-karti">
              <KitapGorseli kitap={kitap} />
              <div className="kart-icerik">
                <p className="kategori-metni">{kitap.kategori}</p>
                <h2><Link to={`/kitaplar/${kitap.id}`} state={{ katalog: parametreler.toString() }}>{kitap.baslik}</Link></h2>
                <p className="yazar">{kitap.yazar} · {kitap.yayinYili}</p>
                <div className="kart-alt">
                  <span className={`etiket ${kitap.raftakiNushaSayisi > 0 ? 'rafta' : 'oduncte'}`}>
                    {kitap.raftakiNushaSayisi > 0 ? `${kitap.raftakiNushaSayisi} rafta` : 'Rafta yok'}
                  </span>
                  <span>{kitap.toplamNushaSayisi} nüsha</span>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
      {sayfaSayisi > 1 && kayitlar.length > 0 && (
        <nav className="sayfalama" aria-label="Katalog sayfaları">
          <button type="button" disabled={sayfa === 1} onClick={() => setParametreler(katalogParametreleri(kategori, onceki, arama))}>Önceki</button>
          <span>{sayfa} / {sayfaSayisi}</span>
          <button type="button" disabled={sayfa >= sayfaSayisi} onClick={() => setParametreler(katalogParametreleri(kategori, sayfa + 1, arama))}>Sonraki</button>
        </nav>
      )}
    </>
  );
}

function KatalogAramasi({ arama, gonder }: { arama: string; gonder: (aranan: string) => void }) {
  const [metin, setMetin] = useState(arama);

  function ara(olay: FormEvent<HTMLFormElement>) {
    olay.preventDefault();
    gonder(metin.trim());
  }

  return (
    <form className="katalog-arama" aria-label="Katalog araması" role="search" onSubmit={ara}>
      <input type="search" aria-label="Kitap adı veya yazar" placeholder="Kitap adı veya yazar" maxLength={150} value={metin} onChange={(olay) => setMetin(olay.target.value)} />
      {arama && <button className="ikincil-dugme" type="button" onClick={() => gonder('')}>Temizle</button>}
      <button className="birincil-dugme" type="submit">Ara</button>
    </form>
  );
}
