const TZ = 'Europe/Istanbul'

const dateFmt = new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short', year: 'numeric', timeZone: TZ })
const timeFmt = new Intl.DateTimeFormat('tr-TR', { hour: '2-digit', minute: '2-digit', timeZone: TZ })

/** "14 Ara 2026" */
export function formatDate(iso: string): string {
  return dateFmt.format(new Date(iso))
}

/** "14 Ara 2026, 23:12" */
export function formatDateTime(iso: string): string {
  const d = new Date(iso)
  return `${dateFmt.format(d)}, ${timeFmt.format(d)}`
}

/** 1,8 · 18,4 gibi Türkçe ondalık */
export function formatNumber(n: number, digits = 1): string {
  return n.toLocaleString('tr-TR', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

/** "%87" · Türkçede yüzde işareti önde yazılır */
export function formatPercent(ratio: number): string {
  return `%${Math.round(ratio * 100)}`
}

/** "−%39" (eksi işareti U+2212). Fark abartılmasın diye aşağı yuvarlanır. */
export function formatChange(ratio: number): string {
  const pct = Math.trunc(Math.abs(ratio) * 100 + 1e-9)
  return `${ratio < 0 ? '−' : '+'}%${pct}`
}

/** "< 0,001" veya "0,002" */
export function formatPValue(p: number): string {
  if (p < 0.001) return '< 0,001'
  return p.toLocaleString('tr-TR', { minimumFractionDigits: 3, maximumFractionDigits: 3 })
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${formatNumber(bytes / 1024)} KB`
  return `${formatNumber(bytes / (1024 * 1024))} MB`
}

export function initials(name: string): string {
  return name.trim().charAt(0).toLocaleUpperCase('tr-TR') || '?'
}

export function firstName(name: string): string {
  return name.trim().split(/\s+/)[0] ?? name
}
