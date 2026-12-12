import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { ApiHatasi } from '../api/istemci';
import { girisTokeniAl, oturumBilgisi } from '../api/oturum';
import type { Kullanici } from '../tipler';

const SAKLAMA_ANAHTARI = 'kampus.kutuphane.oturum';

type Oturum =
  | { durum: 'ziyaretci' }
  | { durum: 'dogrulaniyor'; token: string }
  | { durum: 'baglanti-hatasi'; token: string }
  | { durum: 'acik'; token: string; kullanici: Kullanici };

const OturumContext = createContext<{
  oturum: Oturum;
  girisYap: (kullaniciAdi: string, sifre: string) => Promise<void>;
  cikisYap: () => void;
  yenidenDogrula: () => void;
} | null>(null);

function saklananTokeniOku(): string | null {
  try {
    return localStorage.getItem(SAKLAMA_ANAHTARI);
  } catch {
    return null;
  }
}

function tokeniSakla(token: string | null) {
  try {
    if (token) localStorage.setItem(SAKLAMA_ANAHTARI, token);
    else localStorage.removeItem(SAKLAMA_ANAHTARI);
  } catch {
    // Saklama kapalıysa oturum açık sekmenin belleğinde çalışır.
  }
}

export function OturumSaglayici({ children }: { children: ReactNode }) {
  const [oturum, setOturum] = useState<Oturum>(() => {
    const token = saklananTokeniOku();
    return token ? { durum: 'dogrulaniyor', token } : { durum: 'ziyaretci' };
  });

  useEffect(() => {
    if (oturum.durum !== 'dogrulaniyor') return;
    const denetleyici = new AbortController();
    const { token } = oturum;
    oturumBilgisi(token, denetleyici.signal).then(
      (kullanici) => {
        if (!denetleyici.signal.aborted) setOturum({ durum: 'acik', token, kullanici });
      },
      (hata: unknown) => {
        if (denetleyici.signal.aborted) return;
        if (hata instanceof ApiHatasi && hata.durum === 401) {
          tokeniSakla(null);
          setOturum({ durum: 'ziyaretci' });
        } else {
          setOturum({ durum: 'baglanti-hatasi', token });
        }
      },
    );
    return () => denetleyici.abort();
  }, [oturum]);

  async function girisYap(kullaniciAdi: string, sifre: string) {
    const token = await girisTokeniAl(kullaniciAdi, sifre);
    const kullanici = await oturumBilgisi(token);
    tokeniSakla(token);
    setOturum({ durum: 'acik', token, kullanici });
  }

  function cikisYap() {
    tokeniSakla(null);
    setOturum({ durum: 'ziyaretci' });
  }

  function yenidenDogrula() {
    if (oturum.durum === 'baglanti-hatasi') setOturum({ durum: 'dogrulaniyor', token: oturum.token });
  }

  return (
    <OturumContext.Provider value={{ oturum, girisYap, cikisYap, yenidenDogrula }}>
      {children}
    </OturumContext.Provider>
  );
}

export function useOturum() {
  const baglam = useContext(OturumContext);
  if (baglam === null) throw new Error('OturumSaglayici eksik.');
  return baglam;
}
