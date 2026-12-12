const API_ADRESI = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

export class ApiHatasi extends Error {
  readonly durum: number;

  constructor(durum: number, mesaj: string) {
    super(mesaj);
    this.durum = durum;
  }
}

export async function apiIstek<T>(yol: string, secenekler: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(secenekler.headers);
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const cevap = await fetch(`${API_ADRESI}${yol}`, { ...secenekler, headers });
  if (!cevap.ok) {
    const govde = await cevap.json().catch(() => null);
    let mesaj = 'İstek tamamlanamadı.';
    if (typeof govde?.detail === 'string') mesaj = govde.detail;
    if (cevap.status === 422) mesaj = 'Lütfen form alanlarını kontrol edin.';
    throw new ApiHatasi(cevap.status, mesaj);
  }
  if (cevap.status === 204) return undefined as T;
  return await cevap.json() as T;
}

export function apiJson<T>(yol: string, method: 'POST' | 'PUT' | 'PATCH', govde: unknown, token: string) {
  return apiIstek<T>(yol, {
    method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde),
  }, token);
}
