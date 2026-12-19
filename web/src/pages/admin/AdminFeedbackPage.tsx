import { useState } from 'react'
import { Link } from 'react-router'
import { api } from '@/api'
import { Card, CardTitle, ErrorState, FilterPills, LoadingState, PageHeader, Tag } from '@/components/ui'
import { FALSE_REASON_LABEL } from '@/domain/feedback'
import { SMELL_ORDER, SMELLS } from '@/domain/smells'
import type { SmellKind, Vote } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { cx } from '@/lib/cx'
import { fileName } from '@/lib/findings'
import { formatDateTime } from '@/lib/format'

type SmellFilter = 'all' | SmellKind
type VoteFilter = 'all' | Vote

/** Geri Bildirimler (yalnızca admin): tüm kullanıcıların oyları ve analiz değerlendirmeleri */
export function AdminFeedbackPage() {
  const [smell, setSmell] = useState<SmellFilter>('all')
  // Asıl ilgilenilen yanlış alarmlar; varsayılan olarak onlar gösterilir
  const [vote, setVote] = useState<VoteFilter>('down')
  const rows = useAsync(
    () => api.listAdminFeedback({ smell: smell === 'all' ? undefined : smell, vote: vote === 'all' ? undefined : vote }),
    [smell, vote],
  )
  const ratings = useAsync(() => api.listAdminRatings(), [])

  return (
    <>
      <PageHeader title="Geri Bildirimler" description="Kullanıcıların uyarılara verdiği oylar, yanlış nedenleri ve analiz değerlendirmeleri." />
      <Card className="px-2 pt-2 pb-1">
        <div className="flex flex-col gap-3 px-4 pt-4 pb-3">
          <div className="flex flex-col gap-1">
            <CardTitle>Uyarı geri bildirimleri</CardTitle>
            <span className="text-[13px] text-muted">Kullanıcıların "Doğru mu?" oyları, en yeni başta (en fazla 200)</span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <FilterPills
              label="Oya göre filtrele"
              value={vote}
              onChange={setVote}
              options={[
                { id: 'down' as VoteFilter, label: 'Yanlış' },
                { id: 'up' as VoteFilter, label: 'Doğru' },
                { id: 'all' as VoteFilter, label: 'Tümü' },
              ]}
            />
            <span className="h-6 w-px bg-line" aria-hidden="true" />
            <FilterPills
              label="Koku türüne göre filtrele"
              value={smell}
              onChange={setSmell}
              options={[{ id: 'all' as SmellFilter, label: 'Tüm kokular' }, ...SMELL_ORDER.map((s) => ({ id: s as SmellFilter, label: SMELLS[s].label }))]}
            />
          </div>
        </div>
        {rows.error && <ErrorState error={rows.error} onRetry={rows.reload} />}
        {rows.loading && !rows.data && <LoadingState />}
        {rows.data && (
          <div className="overflow-x-auto">
            <table className={cx('data-table compact min-w-[980px]', rows.loading && 'opacity-60')}>
              <thead>
                <tr>
                  <th scope="col">Tarih</th>
                  <th scope="col">Kullanıcı</th>
                  <th scope="col">Proje</th>
                  <th scope="col">Uyarı</th>
                  <th scope="col">Oy</th>
                  <th scope="col">Neden</th>
                  <th scope="col">
                    <span className="sr-only">İşlem</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.data.map((g) => (
                  <tr key={`${g.analysisId}/${g.findingId}`}>
                    <td className="whitespace-nowrap text-mid">{formatDateTime(g.at)}</td>
                    <th scope="row">
                      <span className="flex flex-col">
                        <span className="text-sm font-semibold text-ink">{g.userName}</span>
                        <span className="text-xs font-normal text-muted">{g.userEmail}</span>
                      </span>
                    </th>
                    <td>{g.project}</td>
                    <td>
                      <span className="flex flex-col gap-1">
                        <span className="flex items-center gap-1.5">
                          <Tag tone="success">{SMELLS[g.smell].label}</Tag>
                          <span className="font-mono text-xs text-muted">{g.ruleId}</span>
                        </span>
                        <span className="font-mono text-xs text-mid" title={g.file}>
                          {g.file ? `${fileName(g.file)}:${g.line}` : '—'}
                        </span>
                      </span>
                    </td>
                    <td>{g.vote === 'down' ? <Tag tone="danger">👎 Yanlış</Tag> : <Tag tone="success">👍 Doğru</Tag>}</td>
                    <td className="max-w-[280px]">
                      {g.vote === 'down' ? (
                        <span className="flex flex-col gap-0.5">
                          <span className={g.reason ? 'font-medium text-ink' : 'text-muted'}>{FALSE_REASON_LABEL[g.reason ?? 'belirtilmedi']}</span>
                          {g.note && <span className="text-xs text-mid">{g.note}</span>}
                        </span>
                      ) : (
                        <span className="text-faint">—</span>
                      )}
                    </td>
                    <td>
                      <Link to={`/analyses/${g.analysisId}/fix/${g.findingId}`} className="text-[13px] font-semibold whitespace-nowrap text-brand">
                        Uyarıyı aç
                      </Link>
                    </td>
                  </tr>
                ))}
                {rows.data.length === 0 && (
                  <tr>
                    <td colSpan={7} className="text-muted">
                      Bu filtrede geri bildirim yok.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card className="flex flex-col gap-3.5 p-6">
        <div className="flex flex-col gap-1">
          <CardTitle>Değerlendirmeler</CardTitle>
          <span className="text-[13px] text-muted">Analizlere verilen yıldızlar ve yorumlar</span>
        </div>
        {ratings.error && <ErrorState error={ratings.error} onRetry={ratings.reload} />}
        {ratings.loading && !ratings.data && <LoadingState />}
        {ratings.data?.length === 0 && <span className="text-sm text-muted">Henüz değerlendirme yok.</span>}
        {ratings.data?.map((r, i, all) => (
          <div key={r.analysisId} className={cx('flex flex-col gap-1.5', i < all.length - 1 && 'border-b border-divider pb-3.5')}>
            <span className="flex flex-wrap justify-between gap-2 text-[13px]">
              <span>
                <span className="font-semibold">{r.project}</span>
                <span className="text-muted"> · {r.userName}</span>
              </span>
              <span className="text-muted">{formatDateTime(r.at)}</span>
            </span>
            <span className="text-sm" aria-label={`${r.stars} / 5 yıldız`}>
              <span className="text-[#E8A33D]">{'★'.repeat(r.stars)}</span>
              <span className="text-star-off">{'★'.repeat(5 - r.stars)}</span>
            </span>
            {r.comment ? <span className="text-sm leading-normal text-mid">{r.comment}</span> : <span className="text-[13px] text-faint">Yorum yazılmamış.</span>}
            <Link to={`/analyses/${r.analysisId}`} className="w-fit text-[13px] font-semibold text-brand">
              Analizi aç
            </Link>
          </div>
        ))}
      </Card>
    </>
  )
}
