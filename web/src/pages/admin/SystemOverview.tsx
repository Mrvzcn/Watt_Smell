import { api } from '@/api'
import { BarRow, Card, CardTitle, ErrorState, GREEN_SCALE, LoadingState } from '@/components/ui'
import { FALSE_REASON_LABEL, FALSE_REASONS } from '@/domain/feedback'
import { SMELLS } from '@/domain/smells'
import type { AdminOverview } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { formatNumber, formatPercent } from '@/lib/format'

type ReasonKey = keyof AdminOverview['ruleAccuracy'][number]['reasons']
const REASON_KEYS: ReasonKey[] = [...FALSE_REASONS.map((r) => r.id), 'belirtilmedi']

/** Sistem genel bakışı: admin'in Dashboard içeriği (DashboardPage) */
export function SystemOverview() {
  const { data: o, error, loading, reload } = useAsync(() => api.getAdminOverview(), [])
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (loading || !o) return <LoadingState />

  const stats = [
    { label: 'Kullanıcı', value: <>{o.stats.users}</> },
    { label: 'Toplam analiz', value: <>{o.stats.analyses}</> },
    {
      label: 'Yanlış uyarı oranı',
      value: o.stats.falsePositiveRate === null ? <span className="text-muted">—</span> : <span className="text-high-strong">{formatPercent(o.stats.falsePositiveRate)}</span>,
    },
    {
      label: `Ortalama memnuniyet${o.stats.ratingCount ? ` · ${o.stats.ratingCount} puan` : ''}`,
      value:
        o.stats.satisfaction === null ? (
          <span className="text-muted">—</span>
        ) : (
          <>
            {formatNumber(o.stats.satisfaction)} <span className="text-base text-muted">/ 5</span>
          </>
        ),
    },
  ]

  const reasonTotals = REASON_KEYS.map((k) => ({ key: k, count: o.ruleAccuracy.reduce((t, r) => t + (r.reasons[k] ?? 0), 0) }))
  const falseTotal = reasonTotals.reduce((t, r) => t + r.count, 0)
  const rules = [...o.ruleAccuracy].sort((a, b) => (b.accuracy ?? -1) - (a.accuracy ?? -1))

  return (
    <>
      <div className="flex flex-wrap gap-4">
        {stats.map((s, i) => (
          <div key={s.label} className="fu-quick flex flex-[1_1_190px] flex-col gap-2 rounded-2xl border border-line bg-white px-5 py-[18px]" style={{ animationDelay: `${(i + 1) * 0.06}s` }}>
            <span className="text-[13px] font-medium text-muted">{s.label}</span>
            <span className="font-display text-[30px] font-bold">{s.value}</span>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap gap-4">
        <Card className="flex flex-[1_1_360px] flex-col gap-[18px] p-6">
          <div className="flex flex-col gap-1">
            <CardTitle>Kural isabeti</CardTitle>
            <span className="text-[13px] text-muted">Kullanıcıların "doğru" işaretlediği uyarıların oranı (tüm kullanıcılar)</span>
          </div>
          {rules.map((r, i) => (
            <BarRow
              key={r.smell}
              label={SMELLS[r.smell].label}
              value={r.accuracy === null ? 'Henüz oy yok' : `${formatPercent(r.accuracy)} · ${r.votes} oy`}
              ratio={r.accuracy ?? 0}
              color={GREEN_SCALE[i] ?? GREEN_SCALE[2]}
              height={10}
            />
          ))}
        </Card>

        <Card className="flex flex-[1_1_360px] flex-col gap-[18px] p-6">
          <div className="flex flex-col gap-1">
            <CardTitle>Yanlış uyarı nedenleri</CardTitle>
            <span className="text-[13px] text-muted">"Neden yanlış?" cevapları · {falseTotal} yanlış oyu</span>
          </div>
          {falseTotal === 0 ? (
            <span className="text-sm text-muted">Henüz yanlış olarak işaretlenen uyarı yok.</span>
          ) : (
            reasonTotals.map((r) => (
              <BarRow key={r.key} label={FALSE_REASON_LABEL[r.key]} value={r.count} ratio={r.count / falseTotal} color={r.key === 'belirtilmedi' ? '#C9D1CC' : '#C2410C'} height={10} />
            ))
          )}
        </Card>
      </div>

      {falseTotal > 0 && (
        <Card className="px-2 pt-2 pb-1">
          <div className="px-4 pt-4 pb-2">
            <CardTitle>Kurala göre yanlış nedenleri</CardTitle>
          </div>
          <div className="overflow-x-auto">
            <table className="data-table compact min-w-[640px]">
              <thead>
                <tr>
                  <th scope="col">Kural</th>
                  {REASON_KEYS.map((k) => (
                    <th key={k} scope="col">
                      {FALSE_REASON_LABEL[k]}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {o.ruleAccuracy.map((r) => (
                  <tr key={r.smell}>
                    <th scope="row">{SMELLS[r.smell].label}</th>
                    {REASON_KEYS.map((k) => (
                      <td key={k} className={r.reasons[k] ? 'font-semibold' : 'text-faint'}>
                        {r.reasons[k] ?? 0}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  )
}
