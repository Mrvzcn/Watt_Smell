import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'
import { api } from '@/api'
import type { User } from '@/domain/types'

const KEY = 'wattsmell.session'

interface AuthValue {
  user: User | null
  login: (email: string, password: string, remember: boolean) => Promise<User>
  register: (name: string, email: string, password: string) => Promise<User>
  logout: () => void
}

const AuthContext = createContext<AuthValue | null>(null)

function readSession(): User | null {
  try {
    const raw = localStorage.getItem(KEY) ?? sessionStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as User) : null
  } catch {
    return null
  }
}

function writeSession(user: User | null, remember: boolean) {
  localStorage.removeItem(KEY)
  sessionStorage.removeItem(KEY)
  if (user) (remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify(user))
}

/**
 * Oturum durumu. Sunucu bağlanınca JWT burada saklanır; şimdilik yalnızca kullanıcı bilgisi.
 * Rol kontrolü arayüzde yalnızca görünürlük içindir, asıl yetki denetimi sunucudadır.
 */
export function AuthProvider({ children, initialUser }: { children: ReactNode; initialUser?: User | null }) {
  const [user, setUser] = useState<User | null>(() => (initialUser !== undefined ? initialUser : readSession()))

  const login = useCallback(async (email: string, password: string, remember: boolean) => {
    const u = await api.login(email, password)
    writeSession(u, remember)
    setUser(u)
    return u
  }, [])

  const register = useCallback(async (name: string, email: string, password: string) => {
    const u = await api.register(name, email, password)
    writeSession(u, false)
    setUser(u)
    return u
  }, [])

  const logout = useCallback(() => {
    writeSession(null, false)
    setUser(null)
  }, [])

  const value = useMemo(() => ({ user, login, register, logout }), [user, login, register, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth, AuthProvider içinde kullanılmalı')
  return ctx
}
