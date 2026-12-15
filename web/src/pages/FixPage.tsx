import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api } from '@/api'
import { Icon } from '@/components/Icon'
import { useToast } from '@/components/Toast'
import { Card, ErrorState, LoadingState, PageHeader, SegmentedTabs } from '@/components/ui'
import { SMELL_ORDER, SMELLS } from '@/domain/smells'
import type { AnalysisResult, Finding, SmellKind } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { cx } from '@/lib/cx'
import { lineDiff, type DiffLine } from '@/lib/diff'
import { downloadBlob } from '@/lib/download'
import { fileName, hasFix, snippetStartLine, type FixableFinding } from '@/lib/findings'

export function FixPage() {
  const { id = '', findingId = '' } = useParams()
  const { data, error, loading, reload } = useAsync(() => api.getAnalysis(id), [id])

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (loading || !data) return <LoadingState label="Düzeltme yükleniyor…" />
  const finding = data.findings.find((f) => f.id === findingId)
  if (!finding) return <ErrorState error={new Error('Bu analizde böyle bir uyarı yok.')} />
  if (!hasFix(finding)) return <NoFix result={data} finding={finding} />
  return <Fix key={finding.id} result={data} finding={finding} />
}

function Fix({ result, finding }: { result: AnalysisResult; finding: FixableFinding }) {
  const navigate = useNavigate()
  const notify = useToast()
  const [applied, setApplied] = useState(false)
  const [busy, setBusy] = useState(false)

  const diff = useMemo(() => lineDiff(finding.before, finding.after), [finding])
  const start = snippetStartLine(finding)
  const delCount = diff.before.filter((l) => l.kind === 'del').length
  const addCount = diff.after.filter((l) => l.kind === 'add').length

  // Sekmeler: analizde bulunan koku türleri; seçince o türün ilk uyarısına gider.
  const fixable = result.findings.filter(hasFix)
  const kinds = SMELL_ORDER.filter((s) => fixable.some((f) => f.smell === s))
  const pickKind = (s: SmellKind) => {
    const first = fixable.find((f) => f.smell === s)
    if (first) navigate(`/analyses/${result.analysis_id}/fix/${first.id}`)
  }

  const run = async (action: 'apply' | 'undo') => {
    setBusy(true)
    try {
      if (action === 'apply') await api.applyFix(result.analysis_id, finding.id)
      else await api.undoFix(result.analysis_id, finding.id)
      setApplied(action === 'apply')
    } catch (e) {
      notify(e instanceof Error ? e.message : 'İşlem tamamlanamadı.')
    } finally {
      setBusy(false)
    }
  }

  const download = async () => {
    const { blob, filename } = await api.downloadFixedFile(result.analysis_id, finding.id)
    downloadBlob(blob, filename)
  }

  return (
    <>
      <PageHeader
        breadcrumb={
          <>
            <Link to={`/analyses/${result.analysis_id}`} className="text-muted no-underline hover:text-ink">
              Analiz Sonuçları
            </Link>{' '}
            / Düzeltme
          </>
        }
        title="Otomatik Düzeltme"
        description={<span className="text-sm">Önerilen değişikliği incele, uygula, istersen geri al.</span>}
        actions={
          kinds.length > 1 && (
            <SegmentedTabs
              label="Koku türü"
              value={finding.smell}
              onChange={pickKind}
              options={kinds.map((k) => ({ id: k, label: SMELLS[k].label }))}
            />
          )
        }
      />

      <Card className="fu-quick d1 flex flex-col overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-line px-5 py-4">
          <Icon name="file" color="#33403A" />
          <span className="font-mono text-sm font-medium" title={finding.file}>
            {fileName(finding.file)}
          </span>
          <span className="rounded-md bg-high-bg px-2 py-[3px] text-xs font-semibold text-high-text">−{delCount}</span>
          <span className="rounded-md bg-brand-soft px-2 py-[3px] text-xs font-semibold text-brand-hover">+{addCount}</span>
          <span className="ml-auto text-[13px] text-muted">Kural: {finding.rule_id}</span>
        </div>
        <div className="flex flex-wrap">
          <CodePane title="ÖNCE" tone="before" lines={diff.before} start={start} />
          <CodePane title="SONRA" tone="after" lines={diff.after} start={start} />
        </div>
      </Card>

      <div className="flex flex-wrap items-stretch gap-4">
        <Card className="flex flex-[2_1_420px] flex-col gap-2.5 p-5">
          <h2 className="m-0 text-base font-semibold">Neden bu düzeltme?</h2>
          <p className="m-0 text-sm leading-relaxed text-mid">
            {finding.message} {SMELLS[finding.smell].fixRationale}
          </p>
        </Card>
        <Card className="flex flex-[1_1_300px] flex-col justify-center gap-3 p-5">
          {applied && (
            <div role="status" className="pop-sm flex items-center gap-2.5 rounded-[10px] bg-brand-soft px-3 py-2.5 text-sm font-semibold text-brand-hover">
              <Icon name="check" strokeWidth={2.4} />
              Düzeltme uygulandı
            </div>
          )}
          <div className="flex flex-wrap gap-2.5">
            {!applied ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => run('apply')}
                className="h-[46px] flex-1 rounded-xl border-none bg-brand text-sm font-semibold whitespace-nowrap text-white transition-colors hover:bg-brand-hover disabled:bg-brand-mid"
              >
                Düzeltmeyi uygula
              </button>
            ) : (
              <button
                type="button"
                disabled={busy}
                onClick={() => run('undo')}
                className="flex h-[46px] flex-1 items-center justify-center gap-2 rounded-xl border border-field bg-white text-sm font-semibold text-ink"
              >
                <Icon name="undo" size={16} strokeWidth={2} />
                Geri al
              </button>
            )}
            <button
              type="button"
              onClick={download}
              className="flex h-[46px] flex-1 items-center justify-center gap-2 rounded-xl border-none bg-panel text-sm font-semibold whitespace-nowrap text-white"
            >
              <Icon name="download" size={16} strokeWidth={2} />
              Dosyayı indir
            </button>
          </div>
        </Card>
      </div>
    </>
  )
}

function CodePane({ title, tone, lines, start }: { title: string; tone: 'before' | 'after'; lines: DiffLine[]; start: number }) {
  const before = tone === 'before'
  return (
    <div className={cx('min-w-0 flex-[1_1_380px]', before && 'border-r border-line')}>
      <div className={cx('px-5 py-2.5 text-xs font-semibold tracking-[.06em]', before ? 'bg-high-wash text-high-text' : 'bg-brand-wash text-brand-hover')}>{title}</div>
      <div className="overflow-x-auto pt-2 pb-3.5 font-mono text-[13px] leading-[26px]">
        {lines.map((l, i) => {
          const changed = l.kind !== 'same'
          return (
            <div
              key={`${i}-${l.text}`}
              className={cx('slide-in pr-5 pl-1.5 whitespace-pre', l.kind === 'del' && 'bg-high-bg', l.kind === 'add' && 'bg-brand-soft')}
              style={{ animationDelay: `${i * 40}ms` }}
            >
              <span className="mr-3.5 inline-block w-9 text-right text-faint select-none">{start + i}</span>
              <span className={cx('inline-block w-3.5 select-none', before ? 'text-high-strong' : 'text-brand-hover')}>{changed ? (before ? '−' : '+') : ''}</span>
              {l.text}
            </div>
          )
        })}
      </div>
    </div>
  )
}

/** Motor bu uyarı için düzeltme üretmediyse (after ve fix null) */
function NoFix({ result, finding }: { result: AnalysisResult; finding: Finding }) {
  const start = snippetStartLine(finding)
  const lines: DiffLine[] = finding.before.split('\n').map((text) => ({ kind: 'same', text }))
  return (
    <>
      <PageHeader
        breadcrumb={
          <>
            <Link to={`/analyses/${result.analysis_id}`} className="text-muted no-underline hover:text-ink">
              Analiz Sonuçları
            </Link>{' '}
            / Düzeltme
          </>
        }
        title="Otomatik Düzeltme"
        description={<span className="text-sm">Bu uyarı için otomatik düzeltme önerisi yok; kodu elle incelemen gerekiyor.</span>}
      />
      <Card className="fu-quick d1 flex flex-col overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-line px-5 py-4">
          <Icon name="file" color="#33403A" />
          <span className="font-mono text-sm font-medium" title={finding.file}>
            {fileName(finding.file)}
          </span>
          <span className="ml-auto text-[13px] text-muted">Kural: {finding.rule_id}</span>
        </div>
        <div className="flex flex-wrap">
          <CodePane title="KOD" tone="before" lines={lines} start={start} />
        </div>
      </Card>
      <Card className="flex flex-col gap-2.5 p-5">
        <h2 className="m-0 text-base font-semibold">Düzeltme önerisi yok</h2>
        <p className="m-0 text-sm leading-relaxed text-mid">{finding.message}</p>
      </Card>
    </>
  )
}
