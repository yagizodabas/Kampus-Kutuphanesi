import type { NushaDurumu } from '../tipler';

export const durumAdlari: Record<NushaDurumu, string> = {
  rafta: 'Rafta',
  oduncte: 'Ödünçte',
  kayip: 'Kayıp',
};

export function DurumEtiketi({ durum }: { durum: NushaDurumu }) {
  return <span className={`etiket ${durum}`}>{durumAdlari[durum]}</span>;
}
