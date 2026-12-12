import { useState, type FormEvent } from 'react';
import { Link, Navigate, useLocation } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { useOturum } from '../context/OturumContext';
import type { Rol } from '../tipler';

const rolSayfasi: Record<Rol, string> = { uye: '/hesabim', kutuphaneci: '/kutuphaneci' };

export function GirisSayfasi() {
  const { oturum, girisYap } = useOturum();
  const { state } = useLocation();
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (oturum.durum === 'acik') {
    const onceki = state?.hedef;
    const icRota = typeof onceki === 'string' && /^(?:\/kutuphaneci|\/hesabim|\/kitaplar\/[1-9]\d*)$/.test(onceki);
    const hedef = icRota ? onceki : rolSayfasi[oturum.kullanici.rol];
    return <Navigate to={hedef} replace />;
  }
  if (oturum.durum === 'dogrulaniyor') return <p className="mesaj" role="status">Oturum doğrulanıyor…</p>;

  async function gonder(olay: FormEvent<HTMLFormElement>) {
    olay.preventDefault();
    setGonderiliyor(true);
    setHata('');
    try {
      await girisYap(kullaniciAdi.trim(), sifre);
    } catch (neden) {
      setHata(neden instanceof ApiHatasi ? neden.message : 'Sunucuya ulaşılamadı. Tekrar deneyin.');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="oturum-karti" aria-labelledby="giris-basligi">
      <h1 id="giris-basligi">Giriş yap</h1>
      {state?.kayitTamam === true && <p className="basari-bildirimi" role="status">Üyeliğin hazır. Kullanıcı adın ve şifrenle giriş yapabilirsin.</p>}
      <form className="oturum-formu" onSubmit={gonder}>
        <div><label htmlFor="giris-kullanici">Kullanıcı adı</label><input id="giris-kullanici" autoComplete="username" required value={kullaniciAdi} onChange={(e) => setKullaniciAdi(e.target.value)} /></div>
        <div><label htmlFor="giris-sifre">Şifre</label><input id="giris-sifre" type="password" autoComplete="current-password" required value={sifre} onChange={(e) => setSifre(e.target.value)} /></div>
        {hata && <p className="hata-bildirimi" role="alert">{hata}</p>}
        <button type="submit" className="birincil-dugme" disabled={gonderiliyor}>{gonderiliyor ? 'Giriş yapılıyor…' : 'Giriş yap'}</button>
      </form>
      <p className="oturum-alt">Henüz hesabın yok mu? <Link to="/kayit">Üye ol</Link></p>
    </section>
  );
}
