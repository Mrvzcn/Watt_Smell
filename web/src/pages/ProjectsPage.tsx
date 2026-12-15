import { useState } from 'react'
import { Link } from 'react-router'
import { api } from '@/api'
import { Icon } from '@/components/Icon'
import { ButtonLink, ErrorState, FilterPills, LoadingState, PageHeader, Pill } from '@/components/ui'
import type { Project, ProjectSource } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { formatDate } from '@/lib/format'

type Filter = 'all' | ProjectSource

export function ProjectsPage() {
  const [filter, setFilter] = useState<Filter>('all')
  const { data, error, loading, reload } = useAsync(() => api.listProjects(), [])
  const list = (data ?? []).filter((p) => filter === 'all' || p.kind === filter)

  return (
    <>
      <PageHeader
        title="Projelerim"
        description="Yüklediğin projeler ve bağlı GitHub depoları."
        actions={
          <ButtonLink to="/analyses/new">
            <Icon name="plus" size={16} strokeWidth={2.2} />
            Proje ekle
          </ButtonLink>
        }
      />

      <div className="flex flex-wrap items-center gap-2">
        <FilterPills
          label="Kaynağa göre filtrele"
          value={filter}
          onChange={setFilter}
          options={[
            { id: 'all', label: 'Tümü' },
            { id: 'github', label: 'GitHub' },
            { id: 'zip', label: 'Zip' },
          ]}
        />
        <span className="ml-auto text-[13px] text-muted">{list.length} proje</span>
      </div>

      {error && <ErrorState error={error} onRetry={reload} />}
      {loading && !data && <LoadingState />}

      <div className="flex flex-wrap gap-4">
        {list.map((p) => (
          <ProjectCard key={p.id} project={p} />
        ))}
        <Link
          to="/analyses/new"
          className="fu d6 lift box-border flex min-h-[200px] max-w-[520px] flex-[1_1_300px] flex-col items-center justify-center gap-2.5 rounded-2xl border-2 border-dashed border-line-strong bg-transparent p-[22px] text-mid no-underline hover:text-mid"
        >
          <span className="flex size-11 items-center justify-center rounded-full border border-line bg-white">
            <Icon name="plus" size={20} strokeWidth={2} color="#0F7A4A" />
          </span>
          <span className="text-[15px] font-semibold">Yeni proje ekle</span>
          <span className="text-[13px] text-muted">Zip yükle veya GitHub deposu bağla</span>
        </Link>
      </div>
    </>
  )
}

function ProjectCard({ project: p }: { project: Project }) {
  const running = p.status === 'running'
  const clean = !running && p.openSmells === 0
  const body = (
    <>
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex size-[42px] flex-none items-center justify-center rounded-xl bg-brand-soft font-display text-base font-bold text-brand-hover">
            {p.name.charAt(0)}
          </span>
          <span className="flex min-w-0 flex-col gap-0.5">
            <span className="text-base font-semibold">{p.name}</span>
            <span className="truncate text-[13px] text-muted">{p.source}</span>
          </span>
        </div>
        {running ? <Pill tone="warning">Analizde</Pill> : clean ? <Pill tone="success">Temiz</Pill> : <Pill tone="danger">Koku var</Pill>}
      </div>
      <div className="flex flex-wrap gap-1.5">
        {p.languages.map((l) => (
          <span key={l} className="rounded-md bg-divider px-2 py-[3px] text-xs font-medium text-mid">
            {l}
          </span>
        ))}
      </div>
      <div className="flex gap-5 border-t border-divider pt-3.5">
        <Metric label="Analiz" value={p.analysisCount} />
        <Metric label="Açık koku" value={running ? '–' : p.openSmells} color={p.openSmells > 0 ? '#B83E0C' : '#0A5C37'} />
        <span className="ml-auto flex flex-col gap-0.5 text-right">
          <span className="text-xs text-muted">Son analiz</span>
          <span className="text-sm font-medium">{running ? 'Analiz ediliyor' : p.lastAnalysisAt ? formatDate(p.lastAnalysisAt) : '–'}</span>
        </span>
      </div>
    </>
  )
  const cls =
    'fu lift lift-border box-border flex max-w-[520px] flex-[1_1_300px] flex-col gap-4 rounded-2xl border border-line bg-white p-[22px] text-ink no-underline hover:text-ink'
  return p.latestAnalysisId ? (
    <Link to={`/analyses/${p.latestAnalysisId}`} className={cls}>
      {body}
    </Link>
  ) : (
    <div className={cls}>{body}</div>
  )
}

function Metric({ label, value, color }: { label: string; value: number | string; color?: string }) {
  return (
    <span className="flex flex-col gap-0.5">
      <span className="text-xs text-muted">{label}</span>
      <span className="text-base font-semibold" style={{ color }}>
        {value}
      </span>
    </span>
  )
}
