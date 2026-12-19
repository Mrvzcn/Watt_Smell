import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api } from '@/api'
import type { User } from '@/domain/types'
import { readSession, SESSION_EXPIRED_EVENT, writeSession } from './session'

interface AuthValue {
  user: User | null
  login: (email: string, password: string, remember: boolean) => Promise<User>
  register: (name: string, email: string, password: string) => Promise<User>
  logout: () => void
}

const AuthContext = createContext<AuthValue | null>(null)

/**
 * Oturum durumu. Giriş / kayıt sunucudan token alır ve tarayıcıda saklar (auth/session.ts);
 * API istekleri bu token'ı kendisi ekler. Sunucu token'ı reddederse (süresi dolmuş vb.)
 * kullanıcı otomatik olarak çıkış yapmış olur ve giriş sayfasına yönlendirilir.
 * Rol kontrolü arayüzde yalnızca görünürlük içindir, asıl yetki denetimi sunucudadır.
 */
export function AuthProvider({ children, initialUser }: { children: ReactNode; initialUser?: User | null }) {
  const [user, setUser] = useState<User | null>(() => (initialUser !== undefined ? initialUser : (readSession()?.user ?? null)))

  const login = useCallback(async (email: string, password: string, remember: boolean) => {
    const session = await api.login(email, password)
    writeSession(session, remember)
    setUser(session.user)
    return session.user
  }, [])

  const register = useCallback(async (name: string, email: string, password: string) => {
    const session = await api.register(name, email, password)
    writeSession(session, false)
    setUser(session.user)
    return session.user
  }, [])

  const logout = useCallback(() => {
    writeSession(null, false)
    setUser(null)
  }, [])

  useEffect(() => {
    window.addEventListener(SESSION_EXPIRED_EVENT, logout)
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, logout)
  }, [logout])

  const value = useMemo(() => ({ user, login, register, logout }), [user, login, register, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth, AuthProvider içinde kullanılmalı')
  return ctx
}
