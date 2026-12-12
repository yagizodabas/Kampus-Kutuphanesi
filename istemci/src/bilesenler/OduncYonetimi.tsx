import { useState, type FormEvent } from 'react';
import { apiIstek, apiJson } from '../api/istemci';
import { useVeri } from '../hooks/useVeri';
import { useYonetimIslemi } from '../hooks/useYonetimIslemi';
import { tarihYaz } from '../tarih';
import type { Kullanici, Nusha, Odunc } from '../tipler';

export function OduncYonetimi({ token }: { token: string }) {
  const { mesaj, bekliyor, yenileme, uygula } = useYonetimIslemi();
  const [gecikmis, setGecikmis] = useState(false);
  const sonuc = useVeri<Odunc[]>(`/oduncler?gecikmis=${gecikmis}`, token, yenileme);

  function oduncVer(olay: FormEvent<HTMLFormElement>) {
    olay.preventDefault();
    const form = olay.currentTarget;
    const veri = new FormData(form);
    const barkod = String(veri.get('barkod')).trim();
    const ad = String(veri.get('kullaniciAdi')).trim();
    void uygula(async () => {
      const [nusha, uye] = await Promise.all([
        apiIstek<Nusha>(`/kutuphaneci/nusha?${new URLSearchParams({ barkod })}`, {}, token),
        apiIstek<Kullanici>(`/kutuphaneci/uye?${new URLSearchParams({ ad })}`, {}, token),
      ]);
      await apiJson('/oduncler', 'POST', { nushaId: nusha.id, kullaniciId: uye.id }, token);
      form.reset();
      setGecikmis(false);
    }, 'Nüsha 14 günlüğüne ödünç verildi.');
  }

  return (
    <section className="yonetim-bolumu" aria-labelledby="odunc-yonetim-baslik">
      <h2 id="odunc-yonetim-baslik">Ödünç ve iade</h2>
      {mesaj && <p className={mesaj.hata ? 'hata-bildirimi' : 'basari-bildirimi'} role={mesaj.hata ? 'alert' : 'status'}>{mesaj.metin}</p>}
      <form className="yonetim-formu yonetim-kutu" onSubmit={oduncVer}>
        <h3>Ödünç ver</h3>
        <div className="yonetim-form-alanlari">
          <label>Nüsha barkodu<input name="barkod" placeholder="K-009-01" required maxLength={40} /></label>
          <label>Üye kullanıcı adı<input name="kullaniciAdi" placeholder="ornek.uye" required minLength={3} maxLength={40} /></label>
        </div>
        <button type="submit" className="birincil-dugme" disabled={bekliyor}>Ödünç ver</button>
      </form>
      <section className="yonetim-kutu odunc-kayitlari" aria-labelledby="odunc-liste-baslik">
        <div className="odunc-liste-basligi">
          <h3 id="odunc-liste-baslik">Ödünç kayıtları</h3>
          <label><input type="checkbox" checked={gecikmis} onChange={(olay) => setGecikmis(olay.target.checked)} /> Yalnız gecikenler</label>
        </div>
        {sonuc.durum === 'yukleniyor' && <p role="status">Ödünç kayıtları yükleniyor…</p>}
        {sonuc.durum === 'hata' && <p role="alert">Ödünç kayıtları yüklenemedi.</p>}
        {sonuc.durum === 'basarili' && (sonuc.veri.length === 0
          ? <p>{gecikmis ? 'Geciken ödünç kaydı yok.' : 'Henüz ödünç kaydı yok.'}</p>
          : <ul className="odunc-listesi">
              {sonuc.veri.map((odunc) => (
                <li key={odunc.id} className="odunc-satiri">
                  <div><strong>{odunc.kitapBasligi}</strong><p>{odunc.barkod} · {odunc.kullaniciAdi}</p></div>
                  <div>
                    <p>Son iade: <time dateTime={odunc.sonIadeTarihi}>{tarihYaz(odunc.sonIadeTarihi)}</time></p>
                    {odunc.iadeTarihi && <p>İade: <time dateTime={odunc.iadeTarihi}>{tarihYaz(odunc.iadeTarihi)}</time></p>}
                  </div>
                  <span className={`etiket ${odunc.gecikmis ? 'kayip' : odunc.durum === 'aktif' ? 'oduncte' : 'rafta'}`}>
                    {odunc.gecikmis ? 'Gecikmiş' : odunc.durum === 'aktif' ? 'Ödünçte' : 'İade edildi'}
                  </span>
                  {odunc.durum === 'aktif' && <button type="button" className="ikincil-dugme" disabled={bekliyor} aria-label={`${odunc.barkod} iade al`} onClick={() => {
                    void uygula(async () => {
                      await apiIstek(`/oduncler/${odunc.id}/iade`, { method: 'POST' }, token);
                    }, 'İade alındı. Nüsha yeniden rafta.');
                  }}>İade al</button>}
                </li>
              ))}
            </ul>)}
      </section>
    </section>
  );
}
