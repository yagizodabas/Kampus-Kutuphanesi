import { useEffect, useState } from 'react';
import { apiIstek } from '../api/istemci';

type Sonuc<T> = { durum: 'yukleniyor' } | { durum: 'basarili'; veri: T } | { durum: 'hata'; hata: unknown };

export function useVeri<T>(yol: string, token?: string, yenileme = 0): Sonuc<T> {
  const [kayit, setKayit] = useState<{ yol: string; token?: string; yenileme: number; sonuc: Sonuc<T> } | null>(null);

  useEffect(() => {
    const denetleyici = new AbortController();
    const { signal } = denetleyici;
    apiIstek<T>(yol, { signal }, token).then(
      (veri) => { if (!signal.aborted) setKayit({ yol, token, yenileme, sonuc: { durum: 'basarili', veri } }); },
      (hata: unknown) => { if (!signal.aborted) setKayit({ yol, token, yenileme, sonuc: { durum: 'hata', hata } }); },
    );
    return () => denetleyici.abort();
  }, [yol, token, yenileme]);

  return kayit?.yol === yol && kayit.token === token && kayit.yenileme === yenileme ? kayit.sonuc : { durum: 'yukleniyor' };
}
