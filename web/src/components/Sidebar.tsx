import { Link, NavLink, useLocation, useNavigate } from 'react-router'
import { useAuth } from '@/auth/AuthContext'
import { cx } from '@/lib/cx'
import { initials } from '@/lib/format'
import { Icon, type IconName } from './Icon'
import { LogoMark } from './Logo'

export type NavId = 'dashboard' | 'projects' | 'new' | 'results' | 'measure' | 'history' | 'reports' | 'users' | 'feedback' | 'settings'

interface NavItem {
  id: NavId
  label: string
  to: string
  icon: IconName
  tag?: string
  adminOnly?: boolean
}

export const NAV_ITEMS: NavItem[] = [
  { id: 'dashboard', label: 'Dashboard', to: '/dashboard', icon: 'dashboard' },
  { id: 'projects', label: 'Projelerim', to: '/projects', icon: 'folder' },
  { id: 'new', label: 'Yeni Analiz', to: '/analyses/new', icon: 'upload' },
  { id: 'results', label: 'Analiz Sonuçları', to: '/analyses/latest', icon: 'search' },
  { id: 'measure', label: 'Enerji Ölçümleri', to: '/measurements', icon: 'bolt', tag: 'P1' },
  { id: 'history', label: 'Analiz Geçmişi', to: '/history', icon: 'clock', tag: 'P1' },
  { id: 'reports', label: 'Raporlar', to: '/reports', icon: 'report', tag: 'P1' },
  { id: 'users', label: 'Kullanıcılar', to: '/users', icon: 'users', adminOnly: true },
  { id: 'feedback', label: 'Geri Bildirimler', to: '/feedback', icon: 'thumbUp', adminOnly: true },
  { id: 'settings', label: 'Ayarlar', to: '/settings', icon: 'sliders', tag: 'P2' },
]

/** Adres çubuğundan etkin menü öğesini bulur. */
export function activeNav(pathname: string): NavId | null {
  if (pathname.startsWith('/dashboard')) return 'dashboard'
  if (pathname.startsWith('/projects')) return 'projects'
  if (pathname === '/analyses/new') return 'new'
  // Düzeltme sayfası (/analyses/:id/fix/:uyari) bir analiz sonucunun alt sayfasıdır.
  if (pathname.startsWith('/analyses/')) return 'results'
  if (pathname.startsWith('/measurements')) return 'measure'
  if (pathname.startsWith('/history')) return 'history'
  if (pathname.startsWith('/reports')) return 'reports'
  if (pathname.startsWith('/users')) return 'users'
  if (pathname.startsWith('/feedback')) return 'feedback'
  if (pathname.startsWith('/settings')) return 'settings'
  return null
}

/**
 * Koyu yan menü. Geniş ekranda solda sabit durur, telefonda üstte yatay kayan menüye dönüşür.
 * Kullanıcılar ve Geri Bildirimler yalnızca admin rolüne görünür.
 */
export function Sidebar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const active = activeNav(pathname)
  const items = NAV_ITEMS.filter((it) => !it.adminOnly || user?.role === 'admin')

  const onLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const userBox = user && (
    <div className="flex items-center gap-2.5 rounded-xl bg-panel-2 p-3 lg:mt-auto">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-panel-avatar text-[13px] font-semibold text-white">
        {initials(user.name)}
      </span>
      <span className="flex min-w-0 flex-1 flex-col">
        <span className="truncate text-sm font-semibold text-white">{user.name}</span>
        <span className="text-xs text-panel-muted">{user.role === 'admin' ? 'Admin' : 'Kullanıcı'}</span>
      </span>
      <button
        type="button"
        onClick={onLogout}
        aria-label="Çıkış yap"
        className="flex rounded-lg border-none bg-transparent p-2 text-panel-text transition-colors hover:bg-panel-active hover:text-white"
      >
        <Icon name="logout" />
      </button>
    </div>
  )

  return (
    <nav
      aria-label="Ana menü"
      className="box-border flex w-full flex-col gap-5 bg-panel px-4 py-5 font-sans text-panel-text lg:sticky lg:top-0 lg:h-screen lg:gap-7 lg:overflow-y-auto lg:py-6"
    >
      <div className="flex items-center justify-between gap-3">
        <Link to="/dashboard" className="flex items-center gap-2.5 px-2 no-underline">
          <LogoMark />
          <span className="flex flex-col">
            <span className="font-display text-lg font-bold tracking-[-0.01em] text-white">WattSmell</span>
            <span className="text-[11px] text-panel-muted">Android enerji analizi</span>
          </span>
        </Link>
        <div className="lg:hidden">{userBox}</div>
      </div>

      <div className="flex flex-col gap-1">
        <span className="hidden px-3 pb-1.5 text-[11px] font-semibold tracking-[0.08em] text-panel-label lg:block">MENÜ</span>
        <ul className="m-0 -mx-1 flex list-none gap-1 overflow-x-auto p-0 px-1 pb-1 lg:mx-0 lg:flex-col lg:overflow-visible lg:px-0 lg:pb-0">
          {items.map((it) => {
            const on = it.id === active
            return (
              <li key={it.id} className="shrink-0">
                <NavLink
                  to={it.to}
                  aria-current={on ? 'page' : undefined}
                  className={cx(
                    'flex items-center gap-3 rounded-[10px] px-3 py-2.5 text-sm font-medium whitespace-nowrap no-underline transition-colors duration-200',
                    on
                      ? 'bg-panel-active text-white shadow-[inset_3px_0_0_#B8F04A] hover:text-white'
                      : 'text-panel-text hover:bg-panel-2 hover:text-white',
                  )}
                >
                  <Icon name={it.icon} />
                  <span className="flex-1">{it.label}</span>
                  {it.tag && <span className="rounded-md bg-panel-line px-1.5 py-0.5 text-[10px] font-semibold text-lime">{it.tag}</span>}
                </NavLink>
              </li>
            )
          })}
        </ul>
      </div>

      <div className="hidden lg:contents">{userBox}</div>
    </nav>
  )
}
