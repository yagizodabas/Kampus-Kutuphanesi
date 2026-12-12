import { Link, useSearchParams } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { KatalogYonetimi } from '../bilesenler/KatalogYonetimi';
import { OduncYonetimi } from '../bilesenler/OduncYonetimi';
import { useOturum } from '../context/OturumContext';
import { useVeri } from '../hooks/useVeri';
import type { KatalogOzeti } from '../tipler';

export function KutuphaneciSayfasi() {
  const { oturum } = useOturum();
  const [parametreler] = useSearchParams();
  if (oturum.durum !== 'acik') return null;
  const sekme = parametreler.get('sekme');

  return (
    <section className="hesap-paneli" aria-labelledby="panel-basligi">
      <h1 id="panel-basligi">Kütüphaneci paneli</h1>
      <nav className="panel-sekmeleri" aria-label="Kütüphaneci işlemleri">
        <Link to="/kutuphaneci" aria-current={!sekme ? 'page' : undefined}>Özet</Link>
        <Link to="?sekme=katalog" aria-current={sekme === 'katalog' ? 'page' : undefined}>Kitap ve nüsha</Link>
        <Link to="?sekme=odunc" aria-current={sekme === 'odunc' ? 'page' : undefined}>Ödünç ve iade</Link>
      </nav>
      {sekme === 'katalog' ? <KatalogYonetimi token={oturum.token} />
        : sekme === 'odunc' ? <OduncYonetimi token={oturum.token} />
        : <KatalogOzetPaneli token={oturum.token} />}
    </section>
  );
}

function KatalogOzetPaneli({ token }: { token: string }) {
  const { cikisYap } = useOturum();
  const sonuc = useVeri<KatalogOzeti>('/kutuphaneci/ozet', token);

  return (
    <>
      <h2>Katalog özeti</h2>
      {sonuc.durum === 'yukleniyor' && <p role="status">Katalog özeti yükleniyor…</p>}
      {sonuc.durum === 'hata' && (
        <div role="alert" className="hata-bildirimi">
          {sonuc.hata instanceof ApiHatasi && sonuc.hata.durum === 401
            ? <><p>Oturum süresi doldu.</p><button type="button" className="ikincil-dugme" onClick={cikisYap}>Yeniden giriş yap</button></>
            : <p>Katalog özeti yüklenemedi.</p>}
        </div>
      )}
      {sonuc.durum === 'basarili' && (
        <dl className="panel-kartlari">
          <div><dt>Toplam kitap</dt><dd>{sonuc.veri.kitapSayisi}</dd></div>
          <div><dt>Raftaki nüsha</dt><dd>{sonuc.veri.rafta}</dd></div>
          <div><dt>Ödünçteki nüsha</dt><dd>{sonuc.veri.oduncte}</dd></div>
          <div><dt>Kayıp nüsha</dt><dd>{sonuc.veri.kayip}</dd></div>
        </dl>
      )}
    </>
  );
}
