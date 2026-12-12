export type NushaDurumu = 'rafta' | 'oduncte' | 'kayip';

export interface Nusha {
  id: number;
  barkod: string;
  durum: NushaDurumu;
}

export interface Kitap {
  id: number;
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
  raftakiNushaSayisi: number;
  toplamNushaSayisi: number;
}

export interface KitapDetay extends Kitap {
  nushalar: Nusha[];
}

export interface KitapSayfasi {
  kayitlar: Kitap[];
  toplam: number;
  sayfa: number;
  boyut: number;
}

export type Rol = 'uye' | 'kutuphaneci';

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  rol: Rol;
}

export interface KatalogOzeti {
  kitapSayisi: number;
  rafta: number;
  oduncte: number;
  kayip: number;
}

export interface Odunc {
  id: number;
  kitapBasligi: string;
  barkod: string;
  kullaniciAdi: string;
  alisTarihi: string;
  sonIadeTarihi: string;
  iadeTarihi: string | null;
  durum: 'aktif' | 'iade_edildi';
  gecikmis: boolean;
}

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kitapBasligi: string;
  olusturmaZamani: string;
  durum: 'bekliyor' | 'iptal';
}
