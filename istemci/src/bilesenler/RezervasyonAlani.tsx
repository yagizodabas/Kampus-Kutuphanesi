import { useState } from 'react';
import { Link } from 'react-router';
import { ApiHatasi, apiJson } from '../api/istemci';
import { useOturum } from '../context/OturumContext';

export function RezervasyonAlani({ kitapId }: { kitapId: number }) {
  const { oturum } = useOturum();
  const [bekliyor, setBekliyor] = useState(false);
  const [hata, setHata] = useState('');
  const [eklendi, setEklendi] = useState(false);

  async function rezerveEt(token: string) {
    setBekliyor(true);
    setHata('');
    try {
      await apiJson('/rezervasyonlar', 'POST', { kitapId }, token);
      setEklendi(true);
    } catch (neden) {
      setHata(neden instanceof ApiHatasi ? neden.message : 'Rezervasyon yapılamadı. Tekrar deneyin.');
    } finally {
      setBekliyor(false);
    }
  }

  if (oturum.durum === 'ziyaretci') {
    return <div className="rezervasyon-alani"><Link className="ikincil-dugme" to="/giris" state={{ hedef: `/kitaplar/${kitapId}` }}>Rezervasyon için giriş yap</Link></div>;
  }
  if (oturum.durum !== 'acik' || oturum.kullanici.rol !== 'uye') return null;

  return (
    <div className="rezervasyon-alani">
      {eklendi
        ? <p className="basari-bildirimi" role="status">Rezervasyon oluşturuldu. <Link to="/hesabim#rezervasyonlarim">Rezervasyonlarımı gör</Link></p>
        : <button type="button" className="birincil-dugme" disabled={bekliyor} onClick={() => void rezerveEt(oturum.token)}>Rezervasyon yap</button>}
      {hata && <p className="hata-bildirimi" role="alert">{hata}</p>}
    </div>
  );
}
