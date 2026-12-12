const bicim = new Intl.DateTimeFormat('tr-TR', { dateStyle: 'medium', timeZone: 'UTC' });

export function tarihYaz(tarih: string): string {
  return bicim.format(new Date(tarih));
}
