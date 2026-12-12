import { useState } from 'react';
import { ApiHatasi } from '../api/istemci';

export function useYonetimIslemi() {
  const [mesaj, setMesaj] = useState<{ metin: string; hata: boolean } | null>(null);
  const [bekliyor, setBekliyor] = useState(false);
  const [yenileme, setYenileme] = useState(0);

  async function uygula(islem: () => Promise<void>, basari: string) {
    setBekliyor(true);
    setMesaj(null);
    try {
      await islem();
      setMesaj({ metin: basari, hata: false });
      setYenileme((onceki) => onceki + 1);
    } catch (neden) {
      setMesaj({ metin: neden instanceof ApiHatasi ? neden.message : 'İşlem tamamlanamadı. Tekrar deneyin.', hata: true });
    } finally {
      setBekliyor(false);
    }
  }

  return { mesaj, bekliyor, yenileme, uygula };
}
