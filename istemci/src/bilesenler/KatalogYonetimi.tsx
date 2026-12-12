import { useState, type FormEvent } from 'react';
import { apiIstek, apiJson } from '../api/istemci';
import { useVeri } from '../hooks/useVeri';
import { useYonetimIslemi } from '../hooks/useYonetimIslemi';
import type { KitapDetay, KitapSayfasi, Nusha } from '../tipler';
import { DurumEtiketi } from './DurumEtiketi';

type Yonetim = ReturnType<typeof useYonetimIslemi>;

export function KatalogYonetimi({ token }: { token: string }) {
  const yonetim = useYonetimIslemi();
  const [secim, setSecim] = useState<number | null>(null);
  const [sayfa, setSayfa] = useState(1);
  const liste = useVeri<KitapSayfasi>(`/kitaplar?sayfa=${sayfa}&boyut=10`, undefined, yonetim.yenileme);

  return (
    <section className="yonetim-bolumu" aria-labelledby="katalog-yonetim-baslik">
      <h2 id="katalog-yonetim-baslik">Kitap ve nüsha yönetimi</h2>
      {yonetim.mesaj && <p className={yonetim.mesaj.hata ? 'hata-bildirimi' : 'basari-bildirimi'} role={yonetim.mesaj.hata ? 'alert' : 'status'}>{yonetim.mesaj.metin}</p>}
      <div className="yonetim-yerlesimi">
        <aside className="yonetim-kutu" aria-label="Yönetilecek kitaplar">
          <button className="birincil-dugme" type="button" aria-pressed={secim === null} disabled={yonetim.bekliyor} onClick={() => setSecim(null)}>Yeni kitap</button>
          {liste.durum === 'yukleniyor' && <p role="status">Kitaplar yükleniyor…</p>}
          {liste.durum === 'hata' && <p role="alert">Kitaplar yüklenemedi.</p>}
          {liste.durum === 'basarili' && (
            <>
              {liste.veri.kayitlar.length === 0 && <p>Bu sayfada kitap yok.</p>}
              <ul className="yonetim-kitap-listesi">
                {liste.veri.kayitlar.map((kitap) => (
                  <li key={kitap.id}><button type="button" aria-pressed={secim === kitap.id} disabled={yonetim.bekliyor} onClick={() => setSecim(kitap.id)}>{kitap.baslik}</button></li>
                ))}
              </ul>
              <div className="yonetim-sayfalama">
                <button type="button" className="ikincil-dugme" disabled={sayfa === 1 || yonetim.bekliyor} onClick={() => setSayfa(sayfa - 1)}>Önceki</button>
                <button type="button" className="ikincil-dugme" disabled={sayfa * 10 >= liste.veri.toplam || yonetim.bekliyor} onClick={() => setSayfa(sayfa + 1)}>Sonraki</button>
              </div>
            </>
          )}
        </aside>
        <div className="yonetim-kutu">
          {secim === null
            ? <KitapFormu key={`yeni-${yonetim.yenileme}`} token={token} yonetim={yonetim} />
            : <KitapDuzenleme key={secim} id={secim} token={token} yonetim={yonetim} silindi={() => setSecim(null)} />}
        </div>
      </div>
    </section>
  );
}

function KitapDuzenleme({ id, token, yonetim, silindi }: { id: number; token: string; yonetim: Yonetim; silindi: () => void }) {
  const sonuc = useVeri<KitapDetay>(`/kitaplar/${id}`, undefined, yonetim.yenileme);
  if (sonuc.durum === 'yukleniyor') return <p role="status">Kitap yükleniyor…</p>;
  if (sonuc.durum === 'hata') return <p role="alert">Kitap yüklenemedi.</p>;
  const kitap = sonuc.veri;

  return (
    <>
      <KitapFormu key={`kitap-${yonetim.yenileme}`} kitap={kitap} token={token} yonetim={yonetim} />
      <button type="button" className="ikincil-dugme tehlike" disabled={yonetim.bekliyor} onClick={() => {
        if (window.confirm(`“${kitap.baslik}” katalogdan silinsin mi?`)) {
          void yonetim.uygula(async () => {
            await apiIstek<void>(`/kitaplar/${id}`, { method: 'DELETE' }, token);
            silindi();
          }, 'Kitap katalogdan silindi.');
        }
      }}>Kitabı sil</button>
      <h3>Nüshalar</h3>
      {kitap.nushalar.map((nusha) => <NushaFormu key={`${nusha.id}-${yonetim.yenileme}`} kitapId={id} nusha={nusha} token={token} yonetim={yonetim} />)}
      <NushaFormu key={`yeni-${yonetim.yenileme}`} kitapId={id} token={token} yonetim={yonetim} />
    </>
  );
}

function KitapFormu({ kitap, token, yonetim }: { kitap?: KitapDetay; token: string; yonetim: Yonetim }) {
  function kaydet(olay: FormEvent<HTMLFormElement>) {
    olay.preventDefault();
    const form = new FormData(olay.currentTarget);
    const veri = {
      baslik: String(form.get('baslik')).trim(), yazar: String(form.get('yazar')).trim(),
      isbn: String(form.get('isbn')).trim().toUpperCase(), yayinYili: Number(form.get('yayinYili')),
      kategori: String(form.get('kategori')).trim(),
    };
    void yonetim.uygula(async () => {
      if (kitap) await apiJson(`/kitaplar/${kitap.id}`, 'PUT', veri, token);
      else await apiJson('/kitaplar', 'POST', { ...veri, ilkNusha: { barkod: String(form.get('barkod')).trim() } }, token);
    }, kitap ? 'Kitap bilgileri güncellendi.' : 'Kitap ve ilk nüshası eklendi.');
  }

  return (
    <form className="yonetim-formu" onSubmit={kaydet}>
      <h3>{kitap ? 'Kitap bilgilerini düzenle' : 'Kitap ekle'}</h3>
      <div className="yonetim-form-alanlari">
        <label>Başlık<input name="baslik" required maxLength={150} defaultValue={kitap?.baslik} /></label>
        <label>Yazar<input name="yazar" required maxLength={120} defaultValue={kitap?.yazar} /></label>
        <label>ISBN<input name="isbn" required maxLength={13} pattern="[0-9]{13}|[0-9]{9}[0-9Xx]" defaultValue={kitap?.isbn} /></label>
        <label>Yayın yılı<input name="yayinYili" type="number" min="1" max="9999" required defaultValue={kitap?.yayinYili} /></label>
        <label>Kategori<input name="kategori" required maxLength={80} defaultValue={kitap?.kategori} /></label>
        {!kitap && <label>İlk nüsha barkodu<input name="barkod" required maxLength={40} /></label>}
      </div>
      <button className="birincil-dugme" type="submit" disabled={yonetim.bekliyor}>{kitap ? 'Kitabı güncelle' : 'Kitabı ekle'}</button>
    </form>
  );
}

function NushaFormu({ kitapId, nusha, token, yonetim }: { kitapId: number; nusha?: Nusha; token: string; yonetim: Yonetim }) {
  function kaydet(olay: FormEvent<HTMLFormElement>) {
    olay.preventDefault();
    const form = new FormData(olay.currentTarget);
    const veri = { barkod: String(form.get('barkod')).trim(), ...(form.has('durum') ? { durum: form.get('durum') } : {}) };
    void yonetim.uygula(async () => {
      const yol = nusha ? `/nushalar/${nusha.id}` : `/kitaplar/${kitapId}/nushalar`;
      await apiJson(yol, nusha ? 'PATCH' : 'POST', veri, token);
    }, nusha ? 'Nüsha güncellendi.' : 'Nüsha eklendi.');
  }

  return (
    <form className="yonetim-formu nusha-formu" aria-label={nusha ? `${nusha.barkod} nüshası` : 'Yeni nüsha'} onSubmit={kaydet}>
      <label>{nusha ? 'Barkod' : 'Yeni nüsha barkodu'}<input name="barkod" required maxLength={40} defaultValue={nusha?.barkod} /></label>
      {nusha?.durum === 'oduncte'
        ? <div><DurumEtiketi durum="oduncte" /></div>
        : <label>Durum<select name="durum" defaultValue={nusha?.durum ?? 'rafta'}><option value="rafta">Rafta</option><option value="kayip">Kayıp</option></select></label>}
      <div className="yonetim-sayfalama">
        <button className="ikincil-dugme" type="submit" disabled={yonetim.bekliyor}>{nusha ? 'Kaydet' : 'Nüsha ekle'}</button>
        {nusha && <button className="ikincil-dugme tehlike" type="button" disabled={yonetim.bekliyor} onClick={() => {
          if (window.confirm(`${nusha.barkod} barkodlu nüsha silinsin mi?`)) {
            void yonetim.uygula(() => apiIstek<void>(`/nushalar/${nusha.id}`, { method: 'DELETE' }, token), 'Nüsha silindi.');
          }
        }}>Sil</button>}
      </div>
    </form>
  );
}
