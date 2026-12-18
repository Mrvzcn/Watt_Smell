import { NavLink, Outlet } from 'react-router'
import { PageHeader } from '@/components/ui'
import { cx } from '@/lib/cx'

/** Admin Paneli sekmeleri; her biri kendi adresinde (yenileyince / paylaşınca aynı sekme açılır) */
const TABS = [
  { to: '/admin', label: 'Genel bakış', end: true },
  { to: '/admin/geri-bildirimler', label: 'Geri bildirimler', end: false },
  { to: '/admin/kullanicilar', label: 'Kullanıcılar', end: false },
]

/** Admin Paneli çerçevesi: başlık + sekmeler; sekmenin içeriği <Outlet /> yerine gelir. */
export function AdminPage() {
  return (
    <>
      <PageHeader
        eyebrow={<span className="self-start rounded-md bg-lime px-2 py-1 text-[11px] font-bold tracking-[.08em] text-ink">ADMIN</span>}
        title="Admin Paneli"
        description="Kural isabeti, kullanıcı geri bildirimleri ve hesap yönetimi."
      />
      <nav aria-label="Admin Paneli sekmeleri" className="flex w-fit flex-wrap rounded-xl bg-tab p-1">
        {TABS.map((t) => (
          <NavLink
            key={t.to}
            to={t.to}
            end={t.end}
            className={({ isActive }) =>
              cx(
                'flex h-[38px] items-center rounded-[9px] px-4 text-sm font-semibold whitespace-nowrap no-underline transition-all duration-200',
                isActive ? 'bg-white text-ink shadow-[0_1px_3px_rgba(15,26,20,.12)]' : 'text-muted hover:text-ink',
              )
            }
          >
            {t.label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </>
  )
}
