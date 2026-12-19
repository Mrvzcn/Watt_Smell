import { useMemo, useState } from 'react'
import { Link } from 'react-router'
import { api } from '@/api'
import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/components/Icon'
import { StatusPill } from '@/components/StatusPill'
import { BarRow, ButtonLink, Card, CardHeader, ErrorState, GREEN_SCALE, LoadingState, SampleBadge, TextLink } from '@/components/ui'
import { SMELLS } from '@/domain/smells'
import { useAsync } from '@/hooks/useAsync'
import { SystemOverview } from '@/pages/admin/SystemOverview'
import { cx } from '@/lib/cx'
import { firstName, formatChange, formatDate, formatPercent } from '@/lib/format'

/** Admin sistemin genelini görür; kullanıcı kendi projelerinin özetini. */
export function DashboardPage() {
  const { user } = useAuth()
  return user?.role === 'admin' ? <AdminDashboard /> : <UserDashboard />
}

function AdminDashboard() {
  const { user } = useAuth()
  return (
    <>
      <div className="fu flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-col gap-1.5">
          <span className="self-start rounded-md bg-lime px-2 py-1 text-[11px] font-bold tracking-[.08em] text-ink">ADMIN</span>
          <h1 className="m-0 font-display text-[34px] font-bold tracking-[-0.02em]">Merhaba, {user ? firstName(user.name) : ''}</h1>
          <p className="m-0 text-[15px] text-muted">Sistemin genel durumu: kullanıcılar, analizler ve kuralların isabeti.</p>
        </div>
        <div className="flex items-center gap-2.5">
          {api.isSample && <SampleBadge />}
          <ButtonLink to="/analyses/new">
            <Icon name="plus" size={16} strokeWidth={2.2} />
            Yeni Analiz
          </ButtonLink>
        </div>
      </div>
      <SystemOverview />
    </>
  )
}

function UserDashboard() {
  const { user } = useAuth()
  const [query, setQuery] = useState('')
  const dash = useAsync(() => api.getDashboard(), [])
  const meas = useAsync(() => api.getMeasurements(), [])

  const recent = useMemo(() => {
    const q = query.trim().toLocaleLowerCase('tr-TR')
    const rows = dash.data?.recent ?? []
    return q ? rows.filter((r) => r.projectName.toLocaleLowerCase('tr-TR').includes(q)) : rows
  }, [dash.data, query])

  const last = meas.data?.results.find((m) => m.smell === 'sensor') ?? meas.data?.results[0]

  return (
    <>
      {/* Üst çubuk */}
      <div className="-mt-2 flex flex-wrap items-center justify-between gap-3">
        <label className="flex h-11 max-w-[420px] flex-[1_1_280px] items-center gap-2 rounded-xl border border-line bg-white px-3.5">
          <Icon name="search" size={16} strokeWidth={2} color="#5B6660" />
          <span className="sr-only">Ara</span>
          <input
            type="search"
            placeholder="Proje, dosya veya koku ara"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="flex-1 border-none bg-transparent text-sm text-ink outline-none"
          />
        </label>
        <div className="flex items-center gap-2.5">
          <ButtonLink to="/analyses/new">
            <Icon name="plus" size={16} strokeWidth={2.2} />
            Yeni Analiz
          </ButtonLink>
        </div>
      </div>

      <div className="fu flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-col gap-1.5">
          <h1 className="m-0 font-display text-[34px] font-bold tracking-[-0.02em]">Merhaba, {user ? firstName(user.name) : ''}</h1>
          <p className="m-0 text-[15px] text-muted">Projelerindeki enerji kokularının genel durumu.</p>
        </div>
        {api.isSample && <SampleBadge />}
      </div>

      {dash.error && <ErrorState error={dash.error} onRetry={dash.reload} />}
      {!dash.data && dash.loading && <LoadingState />}

      {dash.data && (
        <>
          <div className="flex flex-wrap gap-4">
            <StatCard className="d1" label="Projeler" value={dash.data.stats.projects} note={`Bu ay +${dash.data.stats.projectsThisMonth}`} />
            <StatCard className="d2" label="Tamamlanan analiz" value={dash.data.stats.analyses} note={`Bu ay +${dash.data.stats.analysesThisMonth}`} />
            <StatCard
              className="d3"
              label="Bulunan enerji kokusu"
              value={dash.data.stats.smells}
              note={`${dash.data.stats.smellsFixed}'ü düzeltildi`}
              noteMuted
            />
            <div className="fu d4 lift flex flex-[1_1_200px] flex-col gap-2.5 rounded-2xl bg-panel p-5 text-white">
              <span className="text-[13px] font-medium text-panel-text">Uyarı doğruluğu</span>
              <span className="font-display text-[34px] font-bold text-lime">
                {dash.data.stats.accuracy === null ? '–' : formatPercent(dash.data.stats.accuracy)}
              </span>
              <span className="text-[13px] font-medium text-panel-text">
                {dash.data.stats.feedbackCount > 0 ? `${dash.data.stats.feedbackCount} kullanıcı geri bildirimine göre` : 'Henüz geri bildirim yok'}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap gap-4">
            <Card className="fu d3 flex flex-[2_1_420px] flex-col gap-5 p-6">
              <CardHeader title="Koku türlerine göre dağılım" action={<TextLink to="/analyses/latest">Tümünü gör</TextLink>} />
              <div className="flex flex-col gap-[18px]">
                {(() => {
                  const max = Math.max(...dash.data.distribution.map((d) => d.count), 1)
                  return [...dash.data.distribution]
                    .sort((a, b) => b.count - a.count)
                    .map((d, i) => (
                      <BarRow key={d.smell} label={SMELLS[d.smell].problem} value={d.count} ratio={d.count / max} color={GREEN_SCALE[i] ?? GREEN_SCALE[2]} />
                    ))
                })()}
              </div>
            </Card>

            <Card className="fu d4 flex flex-[1_1_280px] flex-col gap-4 p-6">
              <CardHeader title={`Son ölçüm: ${last ? SMELLS[last.smell].label : '–'}`} action={<TextLink to="/measurements">Detay</TextLink>} />
              {last && (
                <>
                  <div className="flex h-[130px] items-end gap-7 border-b border-line px-3">
                    <div className="flex h-full flex-col items-center justify-end">
                      <div className="grow-y w-12 rounded-t-lg bg-high" style={{ height: '100%' }} title={`Kokulu medyan ${last.smelly[2]} mAh`} />
                    </div>
                    <div className="flex h-full flex-col items-center justify-end">
                      <div className="grow-y w-12 rounded-t-lg bg-brand" style={{ height: `${(last.clean[2] / last.smelly[2]) * 100}%` }} title={`Temiz medyan ${last.clean[2]} mAh`} />
                    </div>
                    <div className="ml-auto flex flex-col items-end self-center">
                      <span className="font-display text-[32px] font-bold text-brand">{formatChange(last.clean[2] / last.smelly[2] - 1)}</span>
                      <span className="text-xs text-muted">medyan tüketim</span>
                    </div>
                  </div>
                  <Legend />
                </>
              )}
            </Card>
          </div>

          <Card className="fu d5 flex flex-col px-2 pt-2 pb-1">
            <CardHeader className="px-4 pt-4 pb-2" title="Son analizler" action={<TextLink to="/history">Geçmişe git</TextLink>} />
            <div className="overflow-x-auto">
              <table className="data-table min-w-[640px]">
                <thead>
                  <tr>
                    <th scope="col" className="w-[30%]">Proje</th>
                    <th scope="col" className="w-[18%]">Kaynak</th>
                    <th scope="col" className="w-[16%]">Tarih</th>
                    <th scope="col" className="w-[12%]">Koku</th>
                    <th scope="col" className="w-[24%]">Durum</th>
                  </tr>
                </thead>
                <tbody>
                  {recent.map((a) => (
                    <tr key={a.id}>
                      <th scope="row">
                        {a.status === 'done' ? (
                          <Link to={`/analyses/${a.id}`} className="text-sm font-semibold text-ink no-underline hover:text-brand">
                            {a.projectName}
                          </Link>
                        ) : (
                          <span className="text-sm font-semibold">{a.projectName}</span>
                        )}
                      </th>
                      <td className="text-muted">{a.source === 'github' ? 'GitHub' : 'Zip'}</td>
                      <td className="text-muted">{formatDate(a.createdAt)}</td>
                      <td className="font-semibold">{a.smellCount ?? '–'}</td>
                      <td>
                        <StatusPill status={a.status} />
                      </td>
                    </tr>
                  ))}
                  {recent.length === 0 && (
                    <tr>
                      <td colSpan={5} className="text-muted">
                        {query.trim() ? `“${query}” ile eşleşen analiz yok.` : 'Henüz analiz yok. İlk analizini “Yeni Analiz” ile başlat.'}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </>
  )
}

function StatCard({ label, value, note, noteMuted, className }: { label: string; value: number; note: string; noteMuted?: boolean; className?: string }) {
  return (
    <div className={cx('fu lift flex flex-[1_1_200px] flex-col gap-2.5 rounded-2xl border border-line bg-white p-5', className)}>
      <span className="text-[13px] font-medium text-muted">{label}</span>
      <span className="font-display text-[34px] font-bold">{value}</span>
      <span className={cx('text-[13px] font-medium', noteMuted ? 'text-muted' : 'text-brand')}>{note}</span>
    </div>
  )
}

export function Legend() {
  return (
    <div className="flex gap-4 text-[13px] text-muted">
      <span className="flex items-center gap-1.5">
        <span className="size-2.5 rounded-[3px] bg-high" />
        Kokulu sürüm
      </span>
      <span className="flex items-center gap-1.5">
        <span className="size-2.5 rounded-[3px] bg-brand" />
        Temiz sürüm
      </span>
    </div>
  )
}
