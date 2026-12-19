import type { FalseReason } from './types'

/** "Neden yanlış?" kutusundaki seçenekler, gösterim sırasıyla */
export const FALSE_REASONS: { id: FalseReason; label: string }[] = [
  { id: 'baska_yerde', label: 'Kaynak başka bir yerde kapatılıyor' },
  { id: 'bilincli', label: 'Bilinçli kullanım' },
  { id: 'yanlis_okuma', label: 'Kod yanlış okunmuş' },
  { id: 'diger', label: 'Diğer' },
]

export const FALSE_REASON_LABEL: Record<FalseReason | 'belirtilmedi', string> = {
  ...(Object.fromEntries(FALSE_REASONS.map((r) => [r.id, r.label])) as Record<FalseReason, string>),
  belirtilmedi: 'Belirtilmedi',
}

/** Açıklamanın en fazla uzunluğu (sunucu da aynı sınırı uygular) */
export const NOTE_MAX = 500
