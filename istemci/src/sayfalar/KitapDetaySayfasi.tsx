import { Link, useLocation, useParams } from 'react-router';
import { ApiHatasi } from '../api/istemci';
import { RezervasyonAlani } from '../bilesenler/RezervasyonAlani';
import { DurumEtiketi } from '../bilesenler/DurumEtiketi';
import { KitapGorseli } from '../bilesenler/KitapGorseli';
import { useVeri } from '../hooks/useVeri';
import type { KitapDetay } from '../tipler';

export function KitapDetaySayfasi() {
  const { id } = useParams();
  const { state } = useLocation();
  const katalogSorgusu = typeof state?.katalog === 'string' ? state.katalog : '';
  const sonuc = useVeri<KitapDetay>(`/kitaplar/${encodeURIComponent(id ?? '')}`);

  return (
    <>
      <Link className="geri" to={katalogSorgusu ? `/?${katalogSorgusu}` : '/'}>Kataloğa dön</Link>
      {sonuc.durum === 'yukleniyor' && <p className="mesaj" role="status">Kitap yükleniyor…</p>}
      {sonuc.durum === 'hata' && (
        <div className="mesaj" role="alert">
          <h1>{sonuc.hata instanceof ApiHatasi && sonuc.hata.durum === 404 ? 'Kitap bulunamadı' : 'Kitap yüklenemedi'}</h1>
        </div>
      )}
      {sonuc.durum === 'basarili' && <KitapBilgisi key={sonuc.veri.id} kitap={sonuc.veri} />}
    </>
  );
}

function KitapBilgisi({ kitap }: { kitap: KitapDetay }) {
  return (
    <>
      <section className="detay" aria-labelledby="kitap-basligi">
        <KitapGorseli kitap={kitap} />
        <div className="detay-icerik">
          <p className="kategori-metni">{kitap.kategori}</p>
          <h1 id="kitap-basligi">{kitap.baslik}</h1>
          <p className="yazar">{kitap.yazar}</p>
          <dl>
            <div><dt>Yayın yılı</dt><dd>{kitap.yayinYili}</dd></div>
            <div><dt>ISBN</dt><dd>{kitap.isbn}</dd></div>
          </dl>
          {kitap.raftakiNushaSayisi === 0 && <RezervasyonAlani kitapId={kitap.id} />}
        </div>
      </section>
      <section className="nushalar" aria-labelledby="nusha-basligi">
        <header><h2 id="nusha-basligi">Nüshalar</h2><p>{kitap.toplamNushaSayisi} nüsha · {kitap.raftakiNushaSayisi} rafta</p></header>
        {kitap.nushalar.length > 0 ? (
          <table aria-labelledby="nusha-basligi">
            <thead><tr><th scope="col">Barkod</th><th scope="col">Durum</th></tr></thead>
            <tbody>
              {kitap.nushalar.map((nusha) => (
                <tr key={nusha.id}><td>{nusha.barkod}</td><td><DurumEtiketi durum={nusha.durum} /></td></tr>
              ))}
            </tbody>
          </table>
        ) : <p>Bu kitap için kayıtlı nüsha yok.</p>}
      </section>
    </>
  );
}
