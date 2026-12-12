import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { kayitOl } from '../api/oturum';
import { useOturum } from '../context/OturumContext';

export function KayitSayfasi() {
  const { oturum } = useOturum();
  const navigate = useNavigate();
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (oturum.durum === 'acik') return <Navigate to="/" replace />;
  if (oturum.durum === 'dogrulaniyor') return <p className="mesaj" role="status">Oturum doğrulanıyor…</p>;

  async function gonder(olay: FormEvent<HTMLFormElement>) {
    olay.preventDefault();
    setHata('');
    if (new TextEncoder().encode(sifre).length > 72) {
      setHata('Şifre çok uzun. Daha kısa bir şifre kullan.');
      return;
    }

    setGonderiliyor(true);
    try {
      await kayitOl(kullaniciAdi.trim(), sifre);
      navigate('/giris', { replace: true, state: { kayitTamam: true } });
    } catch (neden) {
      setHata(neden instanceof ApiHatasi ? neden.message : 'Sunucuya ulaşılamadı. Tekrar deneyin.');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="oturum-karti" aria-labelledby="kayit-basligi">
      <h1 id="kayit-basligi">Üye ol</h1>
      <form className="oturum-formu" onSubmit={gonder}>
        <div>
          <label htmlFor="kayit-kullanici">Kullanıcı adı</label>
          <input id="kayit-kullanici" autoComplete="username" aria-describedby="ad-ipucu" pattern="[a-zA-Z0-9_.\-]+" minLength={3} maxLength={40} required value={kullaniciAdi} onChange={(e) => setKullaniciAdi(e.target.value)} />
          <small id="ad-ipucu">3–40 karakter. İngilizce harf, rakam, nokta, kısa çizgi veya alt çizgi.</small>
        </div>
        <div>
          <label htmlFor="kayit-sifre">Şifre</label>
          <input id="kayit-sifre" type="password" autoComplete="new-password" aria-describedby="sifre-ipucu" minLength={8} maxLength={72} required value={sifre} onChange={(e) => setSifre(e.target.value)} />
          <small id="sifre-ipucu">En az 8 karakter.</small>
        </div>
        {hata && <p className="hata-bildirimi" role="alert">{hata}</p>}
        <button type="submit" className="birincil-dugme" disabled={gonderiliyor}>{gonderiliyor ? 'Hesap oluşturuluyor…' : 'Hesap oluştur'}</button>
      </form>
      <p className="oturum-alt">Zaten hesabın var mı? <Link to="/giris">Giriş yap</Link></p>
    </section>
  );
}
