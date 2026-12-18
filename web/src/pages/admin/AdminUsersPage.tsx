import { useMemo, useState } from 'react'
import { api } from '@/api'
import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/components/Icon'
import { useToast } from '@/components/Toast'
import { Card, CardTitle, ErrorState, LoadingState, PageHeader, Pill } from '@/components/ui'
import type { AdminUser, Role } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { cx } from '@/lib/cx'
import { formatDate, formatDateTime, initials } from '@/lib/format'

/** Kullanıcılar (yalnızca admin): liste, rol değiştirme, hesabı devre dışı bırakma */
export function AdminUsersPage() {
  const notify = useToast()
  const { user: me } = useAuth()
  const usersQ = useAsync(() => api.listUsers(), [])
  // Sunucudan dönen güncel hâller (liste yeniden yüklenmeden ekranda görünsün)
  const [changed, setChanged] = useState<Record<string, AdminUser>>({})
  const [busy, setBusy] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const users = useMemo(() => (usersQ.data ?? []).map((u) => changed[u.id] ?? u), [usersQ.data, changed])

  const filtered = useMemo(() => {
    const q = query.trim().toLocaleLowerCase('tr-TR')
    return q ? users.filter((u) => `${u.name} ${u.email}`.toLocaleLowerCase('tr-TR').includes(q)) : users
  }, [users, query])

  const update = async (u: AdminUser, change: { role?: Role; active?: boolean }, done: string) => {
    setBusy(u.id)
    try {
      const updated = await api.updateUser(u.id, change)
      setChanged((c) => ({ ...c, [u.id]: updated }))
      notify(done)
    } catch (e) {
      notify(e instanceof Error ? e.message : 'Kullanıcı güncellenemedi.')
    } finally {
      setBusy(null)
    }
  }

  const header = <PageHeader title="Kullanıcılar" description="Hesaplar, roller ve hesap durumu." />
  if (usersQ.error)
    return (
      <>
        {header}
        <ErrorState error={usersQ.error} onRetry={usersQ.reload} />
      </>
    )
  if (usersQ.loading && !usersQ.data)
    return (
      <>
        {header}
        <LoadingState />
      </>
    )

  return (
    <>
      {header}
      <Card className="px-2 pt-2 pb-1">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 pt-4 pb-2">
          <div className="flex flex-col gap-1">
            <CardTitle>Kullanıcılar ve roller</CardTitle>
            <span className="text-[13px] text-muted">Devre dışı bırakılan hesap giriş yapamaz; verileri silinmez.</span>
          </div>
          <label className="flex h-[38px] items-center gap-2 rounded-[10px] border border-field px-3 focus-within:border-brand">
            <Icon name="search" size={14} strokeWidth={2} color="#5B6660" />
            <span className="sr-only">Kullanıcı ara</span>
            <input type="search" placeholder="Kullanıcı ara" value={query} onChange={(e) => setQuery(e.target.value)} className="w-[180px] border-none bg-transparent text-[13px] outline-none" />
          </label>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table compact min-w-[860px]">
            <thead>
              <tr>
                <th scope="col" className="w-[28%]">Kullanıcı</th>
                <th scope="col" className="w-[14%]">Rol</th>
                <th scope="col" className="w-[9%]">Proje</th>
                <th scope="col" className="w-[9%]">Analiz</th>
                <th scope="col" className="w-[16%]">Son giriş</th>
                <th scope="col" className="w-[10%]">Durum</th>
                <th scope="col" className="w-[14%]">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((u) => {
                const isMe = me?.id === u.id || me?.email.toLowerCase() === u.email.toLowerCase()
                const locked = isMe || busy === u.id
                return (
                  <tr key={u.id} className={cx(!u.active && 'opacity-70')}>
                    <th scope="row">
                      <span className="flex items-center gap-2.5">
                        <span
                          className={cx(
                            'flex size-[34px] items-center justify-center rounded-full text-[13px] font-bold',
                            u.role === 'admin' ? 'bg-brand-soft text-brand-hover' : 'bg-divider text-mid',
                          )}
                        >
                          {avatarText(u)}
                        </span>
                        <span className="flex flex-col">
                          <span className="text-sm font-semibold text-ink">
                            {u.name}
                            {isMe && <span className="font-normal text-muted"> (sen)</span>}
                          </span>
                          <span className="text-xs font-normal text-muted">{u.email}</span>
                        </span>
                      </span>
                    </th>
                    <td>
                      <select
                        aria-label={`${u.name} rolü`}
                        value={u.role}
                        disabled={locked}
                        title={isMe ? 'Kendi rolünü değiştiremezsin' : undefined}
                        onChange={(e) => {
                          const role = e.target.value as Role
                          void update(u, { role }, `${u.name} artık ${role === 'admin' ? 'Admin' : 'Kullanıcı'}.`)
                        }}
                        className="h-9 rounded-[10px] border border-field bg-white px-2.5 text-[13px] text-ink disabled:opacity-60"
                      >
                        <option value="admin">Admin</option>
                        <option value="user">Kullanıcı</option>
                      </select>
                    </td>
                    <td>{u.projectCount}</td>
                    <td>{u.analysisCount}</td>
                    <td className="text-mid" title={`Kayıt: ${formatDate(u.createdAt)}`}>
                      {u.lastLogin ? formatDateTime(u.lastLogin) : <span className="text-faint">Hiç girmedi</span>}
                    </td>
                    <td>{u.active ? <Pill tone="success">Aktif</Pill> : <Pill tone="neutral">Pasif</Pill>}</td>
                    <td>
                      <button
                        type="button"
                        disabled={locked}
                        title={isMe ? 'Kendi hesabını devre dışı bırakamazsın' : undefined}
                        onClick={() =>
                          void update(u, { active: !u.active }, u.active ? `${u.name} devre dışı bırakıldı.` : `${u.name} yeniden etkin.`)
                        }
                        className={cx(
                          'h-9 rounded-[10px] border bg-white px-3 text-[13px] font-semibold whitespace-nowrap disabled:opacity-50',
                          u.active ? 'border-high-bg text-high-strong hover:border-high-strong' : 'border-field text-mid hover:border-line-strong',
                        )}
                      >
                        {u.active ? 'Devre dışı bırak' : 'Etkinleştir'}
                      </button>
                    </td>
                  </tr>
                )
              })}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={7} className="text-muted">
                    Eşleşen kullanıcı yok.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  )
}

/** "[Ekip üyesi 1]" gibi yer tutucularda K1, diğerlerinde baş harf */
function avatarText(u: AdminUser): string {
  const m = u.name.match(/üyesi (\d+)/)
  return m ? `K${m[1]}` : initials(u.name)
}
