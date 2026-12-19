import { useState } from 'react'
import { Link } from 'react-router'
import { api } from '@/api'
import { Icon } from '@/components/Icon'
import { useToast } from '@/components/Toast'
import { Card, CardTitle, ErrorState, LoadingState, PageHeader } from '@/components/ui'
import { useAsync } from '@/hooks/useAsync'
import { downloadBlob } from '@/lib/download'
import { formatDateTime } from '@/lib/format'

/** Eski sürümden yeniye koku sayısı: çok → kırmızı, az → yeşil */
function barColor(ratio: number): string {
  if (ratio > 0.8) return '#D9480F'
  if (ratio > 0.6) return '#E8A33D'
  if (ratio > 0.3) return '#8CC9A6'
  return '#0F7A4A'
}

export function HistoryPage() {
  const notify = useToast()
  const projects = useAsync(() => api.listHistoryProjects(), [])
  const [picked, setProject] = useState<string>('')
  const [withCode, setWithCode] = useState(true)
  /** Hazırlanan rapor: "proje" ya da analiz kimliği */
  const [busy, setBusy] = useState<string | null>(null)

  const project = picked || projects.data?.[0] || ''

  const history = useAsync(() => (project ? api.getHistory(project) : Promise.resolve([])), [project])
  const rows = history.data ?? []
  const chrono = [...rows].reverse()
  const max = Math.max(1, ...chrono.map((r) => r.smellCount ?? 0))

  const makePdf = async (key: string, load: () => Promise<{ blob: Blob; filename: string }>) => {
    setBusy(key)
    try {
      const { blob, filename } = await load()
      downloadBlob(blob, filename)
    } catch (e) {
      notify(e instanceof Error ? e.message : 'PDF rapor oluşturulamadı.')
    } finally {
      setBusy(null)
    }
  }
  const projectPdf = () => makePdf('proje', () => api.downloadProjectReport(project, withCode))
  const analysisPdf = (id: string) => makePdf(id, () => api.downloadAnalysisReport(id, withCode))

  return (
    <>
      <PageHeader
        title="Analiz Geçmişi"
        description="Eski analizler, sürümler ve PDF raporları."
        actions={
          <label className="flex items-center gap-2.5 text-[13px] font-semibold">
            Proje
            <select
              value={project}
              onChange={(e) => setProject(e.target.value)}
              className="h-11 min-w-[200px] rounded-xl border border-field bg-white px-3 text-sm text-ink outline-none focus:border-brand"
            >
              {(projects.data ?? []).map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </label>
        }
      />

      {history.error && <ErrorState error={history.error} onRetry={history.reload} />}
      {projects.error && <ErrorState error={projects.error} onRetry={projects.reload} />}
      {projects.data?.length === 0 && (
        <p className="m-0 text-[15px] text-muted">
          Henüz analiz yok.{' '}
          <Link to="/analyses/new" className="font-semibold">
            İlk analizini başlat
          </Link>
          , geçmişi burada görürsün.
        </p>
      )}

      <div className="flex flex-wrap gap-4">
        <Card className="fu-quick d1 flex flex-[2_1_420px] flex-col gap-[18px] p-6">
          <div className="flex items-center justify-between">
            <CardTitle>Sürümlere göre açık koku sayısı</CardTitle>
            {chrono.length > 1 && (
              <span className="text-[13px] font-semibold text-brand-hover">
                {chrono[0].smellCount} → {chrono[chrono.length - 1].smellCount}
              </span>
            )}
          </div>
          {history.loading && !history.data ? (
            <LoadingState />
          ) : (
            <>
              <div className="flex h-[180px] items-end gap-6 border-b border-field px-2">
                {chrono.map((r, i) => {
                  const ratio = (r.smellCount ?? 0) / max
                  return (
                    <div key={`${project}-${r.id}`} className="flex h-full flex-1 flex-col items-center justify-end gap-1.5">
                      <span className="text-[13px] font-semibold">{r.smellCount ?? '–'}</span>
                      <div
                        className="grow-y w-full max-w-[72px] rounded-t-lg"
                        style={{ height: `${ratio * 85}%`, background: barColor(ratio), animationDelay: `${0.4 + i * 0.1}s` }}
                      />
                    </div>
                  )
                })}
              </div>
              <div className="flex gap-6 px-2 font-mono text-xs text-muted">
                {chrono.map((r) => (
                  <span key={r.id} className="flex-1 text-center">
                    {r.version}
                  </span>
                ))}
              </div>
            </>
          )}
        </Card>

        <Card className="fu-quick d1 flex flex-[1_1_280px] flex-col gap-3.5 p-6">
          <CardTitle>Proje raporu</CardTitle>
          <p className="m-0 text-sm leading-relaxed text-mid">Tüm sürümlerin özetini, son analizin uyarılarını, uygulanan düzeltmeleri ve geri bildirimleri tek PDF'te topla.</p>
          <label className="flex items-center gap-2.5 text-sm text-mid">
            <input type="checkbox" className="size-[18px] accent-brand" checked={withCode} onChange={(e) => setWithCode(e.target.checked)} />
            Önce / sonra kodunu ekle
          </label>
          <button
            type="button"
            onClick={projectPdf}
            disabled={!project || busy !== null}
            className="mt-auto flex h-[46px] items-center justify-center gap-2 rounded-xl border-none bg-panel text-sm font-semibold text-white disabled:opacity-60"
          >
            <Icon name="download" size={16} strokeWidth={2} />
            {busy === 'proje' ? 'Hazırlanıyor…' : 'PDF rapor oluştur'}
          </button>
        </Card>
      </div>

      <Card className="fu-quick d2 px-2 pt-2 pb-1">
        <div className="px-4 pt-4 pb-2">
          <CardTitle>Tüm analizler</CardTitle>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table hoverable min-w-[720px]">
            <thead>
              <tr>
                <th scope="col" className="w-[14%]">Sürüm</th>
                <th scope="col" className="w-[22%]">Tarih</th>
                <th scope="col" className="w-[16%]">Kaynak</th>
                <th scope="col" className="w-[12%]">Koku</th>
                <th scope="col" className="w-[16%]">Düzeltilen</th>
                <th scope="col" className="w-[20%]">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <th scope="row" className="font-mono !text-[13px] font-medium !text-ink">
                    {r.version}
                  </th>
                  <td className="text-mid">{formatDateTime(r.createdAt)}</td>
                  <td className="text-mid">{r.sourceLabel ?? (r.source === 'github' ? 'GitHub' : 'Zip')}</td>
                  <td className="font-semibold">{r.smellCount ?? '–'}</td>
                  <td className={r.fixedCount ? 'font-semibold text-brand-hover' : 'text-muted'}>{r.fixedCount ?? '–'}</td>
                  <td>
                    <span className="flex gap-3.5">
                      <Link to={`/analyses/${r.id}`} className="text-[13px] font-semibold">
                        Aç
                      </Link>
                      <button
                        type="button"
                        onClick={() => analysisPdf(r.id)}
                        disabled={busy !== null}
                        aria-label={`${r.version} PDF raporu`}
                        className="border-none bg-transparent p-0 text-[13px] font-semibold text-brand hover:text-brand-hover disabled:opacity-60"
                      >
                        {busy === r.id ? 'Hazırlanıyor…' : 'PDF'}
                      </button>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  )
}
