import { Link, Navigate, Outlet, useLocation } from 'react-router';
import { useOturum } from '../context/OturumContext';
import type { Rol } from '../tipler';

export function KorumaliRota({ rol }: { rol: Rol }) {
  const { oturum, yenidenDogrula } = useOturum();
  const { pathname } = useLocation();

  if (oturum.durum === 'dogrulaniyor') return <p className="mesaj" role="status">Oturum doğrulanıyor…</p>;
  if (oturum.durum === 'baglanti-hatasi') {
    return <div className="mesaj"><p role="alert">Oturum doğrulanamadı.</p><button type="button" className="ikincil-dugme" onClick={yenidenDogrula}>Yeniden dene</button></div>;
  }
  if (oturum.durum === 'ziyaretci') return <Navigate to="/giris" replace state={{ hedef: pathname }} />;
  if (oturum.kullanici.rol !== rol) {
    return <section className="mesaj"><h1>Bu sayfaya erişiminiz yok</h1><Link to="/">Kataloğa dön</Link></section>;
  }
  return <Outlet />;
}
