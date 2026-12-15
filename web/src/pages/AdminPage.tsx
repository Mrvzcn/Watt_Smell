import { useMemo, useState } from 'react'
import { api } from '@/api'
import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/components/Icon'
import { useToast } from '@/components/Toast'
import { BarRow, Button, Card, CardTitle, ErrorState, GREEN_SCALE, LoadingState, PageHeader, Pill } from '@/components/ui'
import { SMELLS } from '@/domain/smells'
import type { AdminUser, Role } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { cx } from '@/lib/cx'
import { formatNumber, formatPercent, initials } from '@/lib/format'

export function AdminPage() {
  const notify = useToast()
  const { user: me } = useAuth()
  const overview = useAsync(() => api.getAdminOverview(), [])
  const usersQ = useAsync(() => api.listUsers(), [])
  const [roles, setRoles] = useState<Record<string, Role>>({})
  const [query, setQuery] = useState('')
  const users = useMemo(() => (usersQ.data ?? []).map((u) => ({ ...u, role: roles[u.id] ?? u.role })), [usersQ.data, roles])

  const filtered = useMemo(() => {
    const q = query.trim().toLocaleLowerCase('tr-TR')
    return q ? users.filter((u) => `${u.name} ${u.email}`.toLocaleLowerCase('tr-TR').includes(q)) : users
  }, [users, query])

  const changeRole = async (u: AdminUser, role: Role) => {
    const prev = u.role
    setRoles((r) => ({ ...r, [u.id]: role }))
    try {
      await api.setUserRole(u.id, role)
      notify(`${u.name} artık ${role === 'admin' ? 'Admin' : 'Kullanıcı'}.`)
    } catch {
      setRoles((r) => ({ ...r, [u.id]: prev }))
      notify('Rol güncellenemedi.')
    }
  }

  const o = overview.data
  const stats = o
    ? [
        { label: 'Kullanıcı', value: <>{o.stats.users}</> },
        { label: 'Toplam analiz', value: <>{o.stats.analyses}</> },
        { label: 'Yanlış uyarı oranı', value: <span className="text-high-strong">{formatPercent(o.stats.falsePositiveRate)}</span> },
        {
          label: 'Ortalama memnuniyet',
          value: (
            <>
              {formatNumber(o.stats.satisfaction)} <span className="text-base text-muted">/ 5</span>
            </>
          ),
        },
      ]
    : []

  return (
    <>
      <PageHeader
        eyebrow={<span className="self-start rounded-md bg-lime px-2 py-1 text-[11px] font-bold tracking-[.08em] text-ink">ADMIN</span>}
        title="Admin Paneli"
        description="Kullanıcılar, roller ve geri bildirimlerden çıkan kural isabeti."
        actions={
          <Button onClick={() => notify('Davet e-postası sunucu bağlandığında gönderilebilecek.')}>
            <Icon name="userPlus" size={16} strokeWidth={2} />
            Kullanıcı davet et
          </Button>
        }
      />

      {overview.error && <ErrorState error={overview.error} onRetry={overview.reload} />}
      {overview.loading && !o && <LoadingState />}

      {o && (
        <div className="flex flex-wrap gap-4">
          {stats.map((s, i) => (
            <div key={s.label} className="fu-quick flex flex-[1_1_190px] flex-col gap-2 rounded-2xl border border-line bg-white px-5 py-[18px]" style={{ animationDelay: `${(i + 1) * 0.06}s` }}>
              <span className="text-[13px] font-medium text-muted">{s.label}</span>
              <span className="font-display text-[30px] font-bold">{s.value}</span>
            </div>
          ))}
        </div>
      )}

      <Card className="px-2 pt-2 pb-1">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 pt-4 pb-2">
          <CardTitle>Kullanıcılar ve roller</CardTitle>
          <label className="flex h-[38px] items-center gap-2 rounded-[10px] border border-field px-3 focus-within:border-brand">
            <Icon name="search" size={14} strokeWidth={2} color="#5B6660" />
            <span className="sr-only">Kullanıcı ara</span>
            <input type="search" placeholder="Kullanıcı ara" value={query} onChange={(e) => setQuery(e.target.value)} className="w-[180px] border-none bg-transparent text-[13px] outline-none" />
          </label>
        </div>
        {usersQ.error && <ErrorState error={usersQ.error} onRetry={usersQ.reload} />}
        <div className="overflow-x-auto">
          <table className="data-table compact min-w-[760px]">
            <thead>
              <tr>
                <th scope="col" className="w-[30%]">Kullanıcı</th>
                <th scope="col" className="w-[16%]">Rol</th>
                <th scope="col" className="w-[12%]">Proje</th>
                <th scope="col" className="w-[18%]">Son giriş</th>
                <th scope="col" className="w-[12%]">Durum</th>
                <th scope="col" className="w-[12%]">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((u) => {
                const isMe = me?.email.toLowerCase() === u.email.toLowerCase()
                return (
                  <tr key={u.id}>
                    <th scope="row">
                      <span className="flex items-center gap-2.5">
                        <span
                          className={cx(
                            'flex size-[34px] items-center justify-center rounded-full text-[13px] font-bold',
                            u.role === 'admin' && u.id === 'u_1' ? 'bg-panel text-lime' : u.role === 'admin' ? 'bg-brand-soft text-brand-hover' : 'bg-divider text-mid',
                          )}
                        >
                          {avatarText(u)}
                        </span>
                        <span className="flex flex-col">
                          <span className="text-sm font-semibold text-ink">{u.name}</span>
                          <span className="text-xs font-normal text-muted">{u.email}</span>
                        </span>
                      </span>
                    </th>
                    <td>
                      <select
                        aria-label={`${u.name} rolü`}
                        value={u.role}
                        disabled={isMe}
                        title={isMe ? 'Kendi rolünü değiştiremezsin' : undefined}
                        onChange={(e) => changeRole(u, e.target.value as Role)}
                        className="h-9 rounded-[10px] border border-field bg-white px-2.5 text-[13px] text-ink disabled:opacity-60"
                      >
                        <option value="admin">Admin</option>
                        <option value="user">Kullanıcı</option>
                      </select>
                    </td>
                    <td>{u.projectCount}</td>
                    <td className="text-mid">{u.lastLogin}</td>
                    <td>{u.active ? <Pill tone="success">Aktif</Pill> : <Pill tone="neutral">Pasif</Pill>}</td>
                    <td>
                      <button
                        type="button"
                        aria-label={`${u.name} için diğer işlemler`}
                        onClick={() => notify('Hesap işlemleri sunucu bağlandığında açılacak.')}
                        className="size-9 rounded-[10px] border border-line bg-white font-bold text-mid"
                      >
                        ···
                      </button>
                    </td>
                  </tr>
                )
              })}
              {filtered.length === 0 && !usersQ.loading && (
                <tr>
                  <td colSpan={6} className="text-muted">
                    Eşleşen kullanıcı yok.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {o && (
        <div className="flex flex-wrap gap-4">
          <Card className="flex flex-[1_1_360px] flex-col gap-[18px] p-6">
            <div className="flex flex-col gap-1">
              <CardTitle>Kural isabeti</CardTitle>
              <span className="text-[13px] text-muted">Kullanıcıların "doğru" işaretlediği uyarıların oranı</span>
            </div>
            {[...o.ruleAccuracy]
              .sort((a, b) => b.accuracy - a.accuracy)
              .map((r, i) => (
                <BarRow key={r.smell} label={SMELLS[r.smell].label} value={`${formatPercent(r.accuracy)} · ${r.votes} oy`} ratio={r.accuracy} color={GREEN_SCALE[i] ?? GREEN_SCALE[2]} height={10} />
              ))}
          </Card>
          <Card className="flex flex-[1_1_360px] flex-col gap-3.5 p-6">
            <CardTitle>Son yorumlar</CardTitle>
            {o.comments.map((c, i) => (
              <div key={i} className={cx('flex flex-col gap-1.5', i < o.comments.length - 1 && 'border-b border-divider pb-3.5')}>
                <span className="flex justify-between text-[13px]">
                  <span className="font-semibold">
                    {c.project} · {c.stars}/5
                  </span>
                  <span className="text-muted">{c.at}</span>
                </span>
                <span className="text-sm leading-normal text-mid">{c.text}</span>
              </div>
            ))}
          </Card>
        </div>
      )}
    </>
  )
}

/** "[Ekip üyesi 1]" gibi yer tutucularda K1, diğerlerinde baş harf */
function avatarText(u: AdminUser): string {
  const m = u.name.match(/üyesi (\d+)/)
  return m ? `K${m[1]}` : initials(u.name)
}
