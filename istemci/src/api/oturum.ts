import { apiIstek } from './istemci';
import type { Kullanici } from '../tipler';

export function kayitOl(kullaniciAdi: string, sifre: string) {
  return apiIstek<Kullanici>('/auth/kayit', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ kullaniciAdi, sifre }),
  });
}

export async function girisTokeniAl(kullaniciAdi: string, sifre: string): Promise<string> {
  const veri = await apiIstek<{ access_token: string }>('/auth/token', {
    method: 'POST', body: new URLSearchParams({ username: kullaniciAdi, password: sifre }),
  });
  return veri.access_token;
}

export function oturumBilgisi(token: string, signal?: AbortSignal) {
  return apiIstek<Kullanici>('/auth/ben', { signal }, token);
}
