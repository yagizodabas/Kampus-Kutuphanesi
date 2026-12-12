import type { Kitap } from '../tipler';

const renkler: Record<string, string> = {
  'Bilim': 'bakir',
  'Bilgisayar Bilimleri': 'lacivert',
  'Edebiyat': 'mor',
  'Matematik': 'yesil',
  'Tarih': 'yesil',
};

export function KitapGorseli({ kitap }: { kitap: Kitap }) {
  return (
    <div className={`kapak-zemini ${renkler[kitap.kategori] ?? 'lacivert'}`} aria-hidden="true">
      <div className="kapak">
        <span>{kitap.kategori}</span>
        <strong>{kitap.baslik}</strong>
        <small>{kitap.yazar}</small>
      </div>
    </div>
  );
}
