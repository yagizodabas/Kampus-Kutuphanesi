import { Link, NavLink, Route, Routes } from 'react-router';
import { KorumaliRota } from './bilesenler/KorumaliRota';
import { useOturum } from './context/OturumContext';
import { GirisSayfasi } from './sayfalar/GirisSayfasi';
import { HesabimSayfasi } from './sayfalar/HesabimSayfasi';
import { KayitSayfasi } from './sayfalar/KayitSayfasi';
import { KatalogSayfasi } from './sayfalar/KatalogSayfasi';
import { KitapDetaySayfasi } from './sayfalar/KitapDetaySayfasi';
import { KutuphaneciSayfasi } from './sayfalar/KutuphaneciSayfasi';

export function App() {
  const { oturum, cikisYap } = useOturum();

  return (
    <>
      <a className="atlama" href="#icerik">İçeriğe geç</a>
      <header className="ust-bant">
        <div className="kapsayici ust-icerik">
          <Link to="/" className="marka">
            <span className="marka-simgesi" aria-hidden="true"><i /><i /><i /></span>
            Kampüs Kütüphanesi
          </Link>
          <nav aria-label="Ana menü">
            <NavLink to="/" end>Katalog</NavLink>
            {oturum.durum === 'acik' && (
              <>
                {oturum.kullanici.rol === 'kutuphaneci'
                  ? <NavLink to="/kutuphaneci">Kütüphaneci paneli</NavLink>
                  : <NavLink to="/hesabim">Hesabım</NavLink>}
                <button type="button" onClick={cikisYap}>Çıkış yap</button>
              </>
            )}
            {(oturum.durum === 'ziyaretci' || oturum.durum === 'baglanti-hatasi') && (
              <><NavLink to="/giris">Giriş yap</NavLink><NavLink to="/kayit">Üye ol</NavLink></>
            )}
          </nav>
        </div>
      </header>
      <main id="icerik" className="kapsayici" tabIndex={-1}>
        <Routes>
          <Route index element={<KatalogSayfasi />} />
          <Route path="kitaplar/:id" element={<KitapDetaySayfasi />} />
          <Route path="giris" element={<GirisSayfasi />} />
          <Route path="kayit" element={<KayitSayfasi />} />
          <Route element={<KorumaliRota rol="uye" />}><Route path="hesabim" element={<HesabimSayfasi />} /></Route>
          <Route element={<KorumaliRota rol="kutuphaneci" />}><Route path="kutuphaneci" element={<KutuphaneciSayfasi />} /></Route>
          <Route path="*" element={<section className="mesaj"><h1>Sayfa bulunamadı</h1><Link to="/">Kataloğa dön</Link></section>} />
        </Routes>
      </main>
    </>
  );
}
