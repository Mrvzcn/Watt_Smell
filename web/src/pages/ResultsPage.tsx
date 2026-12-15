import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router'
import { api } from '@/api'
import { Icon } from '@/components/Icon'
import { RatingModal } from '@/components/RatingModal'
import { ButtonLink, ErrorState, FilterPills, LoadingState, PageHeader, Tag } from '@/components/ui'
import { SEVERITY_LABEL, SMELL_ORDER, SMELLS } from '@/domain/smells'
import type { AnalysisResult, Finding, Severity, SmellKind, Vote } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { cx } from '@/lib/cx'
import { fileName, flaggedCode, hasFix } from '@/lib/findings'
import { formatDateTime, formatNumber } from '@/lib/format'

type Filter = 'all' | SmellKind

export function ResultsPage() {
  const { id = '' } = useParams()
  const { data, error, loading, reload } = useAsync(() => Promise.all([api.getAnalysis(id), api.listIgnored(id)]), [id])

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (loading || !data) return <LoadingState label="Analiz yükleniyor…" />
  return <Results key={data[0].analysis_id} result={data[0]} initialIgnored={data[1]} />
}

function Results({ result, initialIgnored }: { result: AnalysisResult; initialIgnored: string[] }) {
  const [filter, setFilter] = useState<Filter>('all')
  const [votes, setVotes] = useState<Record<string, Vote | undefined>>({})
  const [ignored, setIgnoredIds] = useState<Set<string>>(() => new Set(initialIgnored))
  const [showIgnored, setShowIgnored] = useState(false)
  const [modal, setModal] = useState(false)

  const active = result.findings.filter((f) => !ignored.has(f.id))
  const findings = active.filter((f) => filter === 'all' || f.smell === filter)
  const ignoredFindings = result.findings.filter((f) => ignored.has(f.id))
  const given = active.filter((f) => votes[f.id]).length
  const suspiciousCount = active.filter((f) => f.status === 'suspicious').length

  const toggleIgnore = (f: Finding, value: boolean) => {
    setIgnoredIds((s) => {
      const next = new Set(s)
      if (value) next.add(f.id)
      else next.delete(f.id)
      return next
    })
    void api.setIgnored(result.analysis_id, f.id, value)
  }

  const vote = (f: Finding, v: Vote) => {
    const next = votes[f.id] === v ? undefined : v
    setVotes((s) => ({ ...s, [f.id]: next }))
    void api.sendFeedback(result.analysis_id, f.id, next ?? null)
  }

  const closeModal = useCallback(() => setModal(false), [])
  const submitRating = useCallback((stars: number, comment: string) => api.rateAnalysis(result.analysis_id, stars, comment), [result.analysis_id])

  const meta = [
    formatDateTime(result.created_at),
    `${result.files_scanned} dosya tarandı`,
    `${formatNumber(result.duration_ms / 1000)} sn`,
    `Motor ${result.engine_version}`,
  ]

  return (
    <>
      <PageHeader
        breadcrumb={
          <>
            <Link to="/projects" className="text-muted no-underline hover:text-ink">
              Projelerim
            </Link>{' '}
            / {result.project}
          </>
        }
        title="Analiz Sonuçları"
        description={<span className="text-sm">{meta.join(' · ')}</span>}
        actions={
          <div className="flex flex-wrap gap-2.5">
            <ButtonLink to="/history" variant="outline" className="px-4">
              <Icon name="download" size={16} strokeWidth={2} />
              PDF rapor
            </ButtonLink>
            <button
              type="button"
              onClick={() => setModal(true)}
              className="flex h-11 items-center gap-2 rounded-xl border-none bg-panel px-4 text-sm font-semibold text-white"
            >
              <Icon name="star" size={16} strokeWidth={2} color="#B8F04A" />
              Analizi değerlendir
            </button>
          </div>
        }
      />

      <div className="flex flex-wrap items-center gap-2">
        <FilterPills
          label="Koku türüne göre filtrele"
          value={filter}
          onChange={setFilter}
          options={[
            { id: 'all' as Filter, label: 'Tümü', count: active.length },
            ...SMELL_ORDER.map((s) => ({ id: s as Filter, label: SMELLS[s].label, count: active.filter((f) => f.smell === s).length })),
          ]}
        />
        <span className="ml-auto text-[13px] text-muted">
          {given} / {active.length} uyarı değerlendirildi
        </span>
      </div>

      {suspiciousCount > 0 && (
        <p className="m-0 max-w-[760px] text-[13px] leading-relaxed text-mid">
          <strong>{suspiciousCount} uyarı şüpheli.</strong> Navigasyon veya adım sayar gibi özelliklerde konumun ya da sensörün açık kalması bilinçli olabilir. Bilerek
          yaptıysan uyarıyı yok sayabilirsin.
        </p>
      )}

      <div className="flex flex-col gap-3">
        {findings.map((f) => (
          <FindingCard
            key={f.id}
            analysisId={result.analysis_id}
            finding={f}
            vote={votes[f.id]}
            onVote={(v) => vote(f, v)}
            onIgnore={f.status === 'suspicious' ? () => toggleIgnore(f, true) : undefined}
          />
        ))}
        {findings.length === 0 && (
          <div className="rounded-2xl border border-line bg-white p-6 text-sm text-muted">
            {result.findings.length === 0
              ? 'Bu analizde enerji kokusu bulunmadı. 🎉'
              : active.length === 0
                ? 'Tüm uyarılar yok sayıldı.'
                : 'Bu filtrede uyarı yok.'}
          </div>
        )}
      </div>

      {ignoredFindings.length > 0 && (
        <section aria-label="Yok sayılan uyarılar" className="flex flex-col gap-3">
          <button
            type="button"
            aria-expanded={showIgnored}
            onClick={() => setShowIgnored((v) => !v)}
            className="flex w-fit items-center gap-2 rounded-[10px] border border-line bg-white px-3.5 py-2 text-[13px] font-semibold text-mid hover:border-line-strong"
          >
            {showIgnored ? 'Yok sayılanları gizle' : 'Yok sayılanları göster'}
            <span className="rounded-full bg-divider px-[7px] py-px text-[11px]">{ignoredFindings.length}</span>
          </button>
          {showIgnored &&
            ignoredFindings.map((f) => <FindingCard key={f.id} analysisId={result.analysis_id} finding={f} ignored onRestore={() => toggleIgnore(f, false)} />)}
        </section>
      )}

      {result.errors.length > 0 && (
        <section aria-label="Okunamayan dosyalar" className="flex flex-col gap-2 rounded-2xl border border-med bg-med-bg/40 px-5 py-4">
          <h2 className="m-0 flex items-center gap-2 text-sm font-semibold text-med-text">
            <Icon name="warning" size={16} strokeWidth={2} />
            {result.errors.length} dosya okunamadı
          </h2>
          <p className="m-0 text-[13px] text-mid">Bu dosyalar taranmadı; içlerindeki kokular listede yok.</p>
          <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
            {result.errors.map((e) => (
              <li key={e.file} className="flex flex-wrap gap-x-3 text-[13px]">
                <span className="font-mono text-mid" title={e.file}>
                  {fileName(e.file)}
                </span>
                <span className="text-muted">{e.message}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="m-0 max-w-[760px] text-[13px] leading-relaxed text-muted">
        Not: Kod, türleri çözmeden yapısal olarak okunur. Kaynak başka bir dosyada kapatılıyorsa uyarı yanlış olabilir; bu durumda yanlış olarak işaretle, geri bildirim aracın
        isabetini ölçmek için kullanılır. Bilinçli kullanımlar "Şüpheli" diye işaretlenir; bunları yok sayabilirsin.
      </p>

      {modal && <RatingModal open onClose={closeModal} onSubmit={submitRating} />}
    </>
  )
}

const SEVERITY_STYLE: Record<Severity, { stripe: string; tone: 'danger' | 'warning' | 'neutral' }> = {
  high: { stripe: 'bg-high', tone: 'danger' },
  medium: { stripe: 'bg-med', tone: 'warning' },
  low: { stripe: 'bg-faint', tone: 'neutral' },
}

type FindingCardProps = {
  analysisId: string
  finding: Finding
} & (
  | { ignored?: false; vote?: Vote; onVote: (v: Vote) => void; onIgnore?: () => void }
  | { ignored: true; onRestore: () => void }
)

function FindingCard(props: FindingCardProps) {
  const { analysisId, finding: f } = props
  const style = SEVERITY_STYLE[f.severity]
  const fbBtn = 'press flex size-10 items-center justify-center rounded-[10px] border'
  const textBtn = 'press flex h-10 items-center gap-1.5 rounded-[10px] border border-field bg-white px-3 text-[13px] font-semibold text-mid hover:border-line-strong'
  return (
    <article
      className={cx(
        'fu-quick hover-shadow flex flex-wrap items-center gap-4 rounded-2xl border border-line bg-white px-5 py-[18px]',
        props.ignored && 'opacity-70',
      )}
    >
      <span className={cx('w-1.5 flex-none self-stretch rounded-[3px]', props.ignored ? 'bg-divider' : style.stripe)} aria-hidden="true" />
      <div className="flex min-w-0 flex-[1_1_360px] flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Tag tone="success">{SMELLS[f.smell].label}</Tag>
          <Tag tone={style.tone}>{SEVERITY_LABEL[f.severity]}</Tag>
          {f.status === 'suspicious' && (
            <span title="Kesin hata değil; bilinçli kullanım olabilir.">
              <span className="rounded-md border border-med bg-divider px-2 py-[2px] text-xs font-semibold text-med-text">Şüpheli</span>
            </span>
          )}
          {props.ignored && <Tag tone="plain">Yok sayıldı</Tag>}
          <span className="font-mono text-[13px] text-mid" title={f.file}>
            {fileName(f.file)}:{f.line}
          </span>
        </div>
        <span className="text-[15px] leading-[1.45] font-medium">{f.message}</span>
        <code className="overflow-x-auto rounded-lg border border-divider bg-subtle px-2.5 py-2 font-mono text-[12.5px] whitespace-pre text-mid">
          <span className="text-faint">{f.line}  </span>
          {flaggedCode(f)}
        </code>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {props.ignored ? (
          <button type="button" onClick={props.onRestore} className={textBtn}>
            <Icon name="undo" size={15} strokeWidth={2} />
            Geri al
          </button>
        ) : (
          <>
            <span className="text-xs text-muted">Doğru mu?</span>
            <button
              type="button"
              aria-label="Uyarı doğru"
              aria-pressed={props.vote === 'up'}
              onClick={() => props.onVote('up')}
              className={cx(fbBtn, props.vote === 'up' ? 'border-brand bg-brand text-white' : 'border-field bg-white text-mid')}
            >
              <Icon name="thumbUp" size={17} strokeWidth={1.9} />
            </button>
            <button
              type="button"
              aria-label="Yanlış uyarı"
              aria-pressed={props.vote === 'down'}
              onClick={() => props.onVote('down')}
              className={cx(fbBtn, props.vote === 'down' ? 'border-high-strong bg-high-strong text-white' : 'border-field bg-white text-mid')}
            >
              <Icon name="thumbDown" size={17} strokeWidth={1.9} />
            </button>
            {props.onIgnore && (
              <button type="button" onClick={props.onIgnore} className={textBtn} title="Bilerek yaptıysan bu uyarıyı listeden çıkar">
                Yok say
              </button>
            )}
          </>
        )}
        {!hasFix(f) ? (
          <Link
            to={`/analyses/${analysisId}/fix/${f.id}`}
            className="ml-1 flex h-10 items-center rounded-[10px] px-2 text-[13px] text-muted underline-offset-2 hover:text-ink"
          >
            Düzeltme önerisi yok
          </Link>
        ) : (
        <Link
          to={`/analyses/${analysisId}/fix/${f.id}`}
          className="ml-1 flex h-10 items-center gap-1.5 rounded-[10px] bg-brand px-3.5 text-[13px] font-semibold text-white no-underline hover:bg-brand-hover hover:text-white"
        >
          Düzeltmeyi gör
          <Icon name="arrowRight" size={14} strokeWidth={2.2} />
        </Link>
        )}
      </div>
    </article>
  )
}
