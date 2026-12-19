import type { User } from '@/domain/types'

/**
 * Oturumun tarayıcıda saklanması.
 *
 * Oturum = kullanıcı bilgisi + sunucunun verdiği token (JWT). "Beni hatırla" seçiliyse
 * localStorage'da (tarayıcı kapansa da kalır), değilse sessionStorage'da (sekme kapanınca silinir) durur.
 *
 * Buradaki rol yalnızca menüde neyin görüneceğine karar vermek içindir. Kullanıcı bunu
 * elle değiştirse bile sunucu her istekte token'ı ve rolü kendisi kontrol eder.
 */
export interface Session {
  user: User
  /** Sunucunun verdiği JWT. Örnek veriyle çalışırken boştur. */
  token: string
}

const KEY = 'wattsmell.session'

/** Sunucu "oturum geçersiz" (401) dediğinde yayınlanan olay; AuthProvider dinler ve çıkış yapar. */
export const SESSION_EXPIRED_EVENT = 'wattsmell:oturum-bitti'

export function readSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY) ?? sessionStorage.getItem(KEY)
    if (!raw) return null
    const s = JSON.parse(raw) as Partial<Session>
    // Eski sürümde yalnızca kullanıcı saklanıyordu; onu geçersiz say.
    return s.user && typeof s.token === 'string' ? (s as Session) : null
  } catch {
    return null
  }
}

export function writeSession(session: Session | null, remember: boolean) {
  localStorage.removeItem(KEY)
  sessionStorage.removeItem(KEY)
  if (session) (remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify(session))
}

export const readToken = (): string | null => readSession()?.token || null
