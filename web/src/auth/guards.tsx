import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import type { Role } from '@/domain/types'
import { useAuth } from './AuthContext'

/** Giriş yapılmamışsa /login'e yönlendirir, dönüş adresini saklar. */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const location = useLocation()
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}

/** Rolü yetmeyen kullanıcıyı Dashboard'a gönderir. */
export function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const { user } = useAuth()
  if (user?.role !== role) return <Navigate to="/dashboard" replace />
  return children
}
