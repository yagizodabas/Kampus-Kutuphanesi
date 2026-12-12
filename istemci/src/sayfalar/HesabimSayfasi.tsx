import { useEffect } from 'react';
import { Link, useLocation } from 'react-router';
import { apiIstek } from '../api/istemci';
import { useOturum } from '../context/OturumContext';
import { useVeri } from '../hooks/useVeri';
import { useYonetimIslemi } from '../hooks/useYonetimIslemi';
import { tarihYaz } from '../tarih';
import type { Odunc, Rezervasyon } from '../tipler';

const zamanBicimi = new Intl.DateTimeFormat('tr-TR', { dateStyle: 'medium', timeStyle: 'short' });

export function HesabimSayfasi() {
  const { oturum } = useOturum();
  if (oturum.durum !== 'acik') return null;

  return (
    <section className="hesap-paneli" aria-labelledby="hesap-basligi">
      <h1 id="hesap-basligi">Hesabım</h1>
      <p className="yazar"><strong>{oturum.kullanici.kullaniciAdi}</strong> · Üye</p>
      <UyeKayitlari token={oturum.token} />
    </section>
  );
}

function UyeKayitlari({ token }: { token: string }) {
  const { hash } = useLocation();
  const oduncler = useVeri<Odunc[]>('/oduncler/benim', token);
  const { mesaj, bekliyor, yenileme, uygula } = useYonetimIslemi();
  const rezervasyonlar = useVeri<Rezervasyon[]>('/rezervasyonlar/benim', token, yenileme);

  useEffect(() => {
    if (hash === '#rezervasyonlarim') document.getElementById('rezervasyonlarim')?.focus();
  }, [hash]);

  return (
    <>
      <section className="yonetim-kutu uye-kayitlari" aria-labelledby="odunclerim">
        <h2 id="odunclerim">Ödünçlerim</h2>
        {oduncler.durum === 'yukleniyor' && <p role="status">Ödünçler yükleniyor…</p>}
        {oduncler.durum === 'hata' && <p role="alert">Ödünçler yüklenemedi.</p>}
        {oduncler.durum === 'basarili' && (oduncler.veri.length === 0 ? <p>Henüz ödünç kaydın yok.</p> : (
          <ul className="odunc-listesi">
            {oduncler.veri.map((odunc) => (
              <li key={odunc.id} className="odunc-satiri">
                <div><strong>{odunc.kitapBasligi}</strong><p>{odunc.barkod}</p></div>
                <div>
                  <p>Son iade: <time dateTime={odunc.sonIadeTarihi}>{tarihYaz(odunc.sonIadeTarihi)}</time></p>
                  {odunc.iadeTarihi && <p>İade: <time dateTime={odunc.iadeTarihi}>{tarihYaz(odunc.iadeTarihi)}</time></p>}
                </div>
                <span className={`etiket ${odunc.gecikmis ? 'kayip' : odunc.durum === 'aktif' ? 'oduncte' : 'rafta'}`}>
                  {odunc.gecikmis ? 'Gecikmiş' : odunc.durum === 'aktif' ? 'Ödünçte' : 'İade edildi'}
                </span>
              </li>
            ))}
          </ul>
        ))}
      </section>
      <section className="yonetim-kutu uye-kayitlari" aria-labelledby="rezervasyonlarim">
        <h2 id="rezervasyonlarim" tabIndex={-1}>Rezervasyonlarım</h2>
        {mesaj && <p className={mesaj.hata ? 'hata-bildirimi' : 'basari-bildirimi'} role={mesaj.hata ? 'alert' : 'status'}>{mesaj.metin}</p>}
        {rezervasyonlar.durum === 'yukleniyor' && <p role="status">Rezervasyonlar yükleniyor…</p>}
        {rezervasyonlar.durum === 'hata' && <p role="alert">Rezervasyonlar yüklenemedi.</p>}
        {rezervasyonlar.durum === 'basarili' && (rezervasyonlar.veri.length === 0 ? <p>Henüz rezervasyonun yok.</p> : (
          <ul className="odunc-listesi">
            {rezervasyonlar.veri.map((rezervasyon) => (
              <li key={rezervasyon.id} className="odunc-satiri">
                <Link to={`/kitaplar/${rezervasyon.kitapId}`}>{rezervasyon.kitapBasligi}</Link>
                <time dateTime={rezervasyon.olusturmaZamani}>{zamanBicimi.format(new Date(rezervasyon.olusturmaZamani))}</time>
                <span className={`etiket ${rezervasyon.durum === 'bekliyor' ? 'oduncte' : 'kayip'}`}>
                  {rezervasyon.durum === 'bekliyor' ? 'Bekliyor' : 'İptal edildi'}
                </span>
                {rezervasyon.durum === 'bekliyor' && (
                  <button type="button" className="ikincil-dugme tehlike" disabled={bekliyor} onClick={() => {
                    void uygula(() => apiIstek<void>(`/rezervasyonlar/${rezervasyon.id}`, { method: 'DELETE' }, token), 'Rezervasyon iptal edildi.');
                  }}>Rezervasyonu iptal et</button>
                )}
              </li>
            ))}
          </ul>
        ))}
      </section>
    </>
  );
}
