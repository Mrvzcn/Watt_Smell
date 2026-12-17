import { useEffect, useRef, useState, type DragEvent } from 'react'
import { Link } from 'react-router'
import { api } from '@/api'
import { Icon } from '@/components/Icon'
import { Card, CardTitle, SegmentedTabs } from '@/components/ui'
import { SMELL_ORDER, SMELLS } from '@/domain/smells'
import type { AnalysisSource, AnalysisStep, SmellKind } from '@/domain/types'
import { cx } from '@/lib/cx'
import { formatBytes } from '@/lib/format'
import { validateGithub, validateZip } from '@/lib/validation'

type Src = 'zip' | 'git'

const PLACEHOLDER_STEPS: AnalysisStep[] = [
  { label: 'Dosya alındı', note: 'Zip veya GitHub deposu' },
  { label: 'Güvenlik kontrolü', note: 'Boyut sınırı ve zip yolları' },
  { label: 'Kod ayrıştırılıyor', note: 'tree-sitter · Java/Kotlin dosyaları' },
  { label: 'Kurallar çalışıyor', note: 'WakeLock, Konum, Sensör' },
  { label: 'Sonuçlar hazır', note: 'Düzeltme önerileri üretildi' },
]

export function NewAnalysisPage() {
  const [src, setSrc] = useState<Src>('zip')
  const [file, setFile] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [url, setUrl] = useState('')
  const [branch, setBranch] = useState('')
  const [smells, setSmells] = useState<SmellKind[]>([...SMELL_ORDER])
  const [error, setError] = useState<string | null>(null)
  const [steps, setSteps] = useState<AnalysisStep[]>(PLACEHOLDER_STEPS)
  const [step, setStep] = useState(-1)
  const [result, setResult] = useState<{ analysisId: string; findingCount: number } | null>(null)
  const alive = useRef(true)
  // StrictMode geliştirme modunda bileşeni bağlayıp söküp yeniden bağlar; bu yüzden
  // yeniden bağlanınca alive tekrar true yapılmalı, yoksa ilerleme hiç güncellenmez.
  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  const done = result !== null
  const running = step >= 0 && !done
  const pct = step < 0 ? 0 : Math.min(100, Math.round((Math.min(step, steps.length) / steps.length) * 100))

  const toggleSmell = (s: SmellKind) => setSmells((xs) => (xs.includes(s) ? xs.filter((x) => x !== s) : [...xs, s]))

  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files[0]
    if (f) {
      setFile(f)
      setError(null)
    }
  }

  const start = async () => {
    const problem = src === 'zip' ? validateZip(file) : validateGithub(url, branch)
    const err = problem ?? (smells.length === 0 ? 'En az bir koku seç.' : null)
    setError(err)
    if (err) return
    const source: AnalysisSource = src === 'zip' ? { kind: 'zip', file: file! } : { kind: 'github', url: url.trim(), branch: branch.trim() || 'main' }
    setResult(null)
    setStep(0)
    try {
      const r = await api.startAnalysis({ source, smells }, (i, s) => {
        if (!alive.current) return
        setSteps(s)
        setStep(i)
      })
      if (alive.current) setResult(r)
    } catch (e) {
      if (!alive.current) return
      setStep(-1)
      setError(e instanceof Error ? e.message : 'Analiz başlatılamadı.')
    }
  }

  return (
    <>
      <div className="fu flex flex-col gap-1.5">
        <h1 className="m-0 font-display text-[34px] font-bold tracking-[-0.02em]">Yeni Analiz</h1>
        <p className="m-0 text-[15px] text-muted">Android projeni yükle, hangi enerji kokularının aranacağını seç.</p>
      </div>

      <div className="flex flex-wrap items-start gap-5">
        <Card className="fu d1 flex flex-[3_1_460px] flex-col gap-5 p-6">
          <SegmentedTabs
            label="Kaynak"
            tone="divider"
            className="max-w-[360px]"
            value={src}
            onChange={(v) => {
              setSrc(v)
              setError(null)
            }}
            options={[
              { id: 'zip', label: 'Zip yükle' },
              { id: 'git', label: 'GitHub deposu' },
            ]}
          />

          {src === 'zip' ? (
            <label
              onDragOver={(e) => {
                e.preventDefault()
                setDragging(true)
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
              className={cx(
                'drop-zone relative flex cursor-pointer flex-col items-center gap-3 rounded-2xl border-2 border-dashed px-6 py-10 text-center focus-within:border-brand',
                dragging ? 'border-brand bg-brand-tint' : 'border-line-strong',
              )}
            >
              <span className="bob flex size-14 items-center justify-center rounded-2xl bg-brand-soft">
                <Icon name="upload" size={26} strokeWidth={2} color="#0F7A4A" />
              </span>
              {file ? (
                <>
                  <span className="text-base font-semibold break-all">{file.name}</span>
                  <span className="text-[13px] text-muted">
                    {formatBytes(file.size)} · <span className="font-semibold text-brand">başka dosya seç</span>
                  </span>
                </>
              ) : (
                <>
                  <span className="text-base font-semibold">Zip dosyasını buraya sürükle</span>
                  <span className="text-[13px] text-muted">
                    veya <span className="font-semibold text-brand">bilgisayarından seç</span> · en fazla 50 MB · .zip
                  </span>
                </>
              )}
              <input
                type="file"
                accept=".zip,application/zip"
                className="absolute size-px opacity-0"
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null)
                  setError(null)
                }}
              />
            </label>
          ) : (
            <div className="flex flex-col gap-3.5">
              <label className="flex flex-col gap-1.5 text-[13px] font-semibold">
                Depo adresi
                <input className="field text-sm" type="url" placeholder="https://github.com/kullanici/proje" value={url} onChange={(e) => setUrl(e.target.value)} />
              </label>
              <label className="flex flex-col gap-1.5 text-[13px] font-semibold">
                Dal (branch)
                <input className="field text-sm" type="text" placeholder="main" value={branch} onChange={(e) => setBranch(e.target.value)} />
              </label>
              <p className="m-0 text-[13px] text-muted">Yalnızca herkese açık depolar. Depo indirilir, kaynak dosyalar okunur.</p>
            </div>
          )}

          <fieldset className="m-0 flex flex-col gap-2.5 border-none p-0">
            <legend className="mb-2.5 p-0 text-[13px] font-semibold">Aranacak kokular</legend>
            <div className="flex flex-wrap gap-2.5">
              {SMELL_ORDER.map((s) => {
                const on = smells.includes(s)
                return (
                  <label
                    key={s}
                    className={cx(
                      'flex flex-[1_1_180px] items-center gap-2.5 rounded-xl border px-3.5 py-3 text-sm font-medium transition-colors',
                      on ? 'border-brand-border bg-brand-tint' : 'border-field bg-white',
                    )}
                  >
                    <input type="checkbox" className="size-[18px] accent-brand" checked={on} onChange={() => toggleSmell(s)} />
                    {SMELLS[s].pickerLabel}
                  </label>
                )
              })}
              <label className="flex flex-[1_1_180px] items-center gap-2.5 rounded-xl border border-dashed border-field px-3.5 py-3 text-sm font-medium text-muted">
                <input type="checkbox" disabled className="size-[18px]" />
                Sık sorgulama
                <span className="rounded-md bg-divider px-1.5 py-0.5 text-[11px] font-semibold">Yakında</span>
              </label>
            </div>
          </fieldset>

          {error && (
            <p role="alert" className="m-0 rounded-[10px] bg-high-bg px-3 py-2.5 text-sm font-medium text-high-text">
              {error}
            </p>
          )}

          <button
            type="button"
            onClick={start}
            disabled={running}
            className={cx(
              'flex h-[50px] items-center justify-center gap-2.5 rounded-xl border-none text-[15px] font-semibold text-white transition-colors',
              running ? 'bg-brand-mid' : 'bg-brand hover:bg-brand-hover',
            )}
          >
            {running && <span className="spinner size-4 rounded-full border-2 border-white/35 border-t-white" />}
            {running ? 'Analiz ediliyor…' : done ? 'Yeniden analiz et' : 'Analizi başlat'}
          </button>
        </Card>

        <aside className="fu d2 flex flex-[2_1_320px] flex-col gap-4">
          <Card className="flex flex-col gap-[18px] p-6" aria-live="polite">
            <div className="flex items-center justify-between">
              <CardTitle>Analiz durumu</CardTitle>
              <span className="font-mono text-[13px] font-medium text-brand">%{pct}</span>
            </div>
            <div className="h-2 overflow-hidden rounded bg-divider">
              <div className="h-full rounded bg-brand transition-[width] duration-600 ease-[cubic-bezier(.2,.7,.2,1)]" style={{ width: `${pct}%` }} />
            </div>
            <ol className="m-0 flex list-none flex-col gap-3.5 p-0">
              {steps.map((s, i) => {
                const isDone = step > i || done
                const active = step === i && !done
                return (
                  <li key={s.label} className="flex items-center gap-3 text-sm">
                    <span
                      className={cx(
                        'flex size-6 flex-none items-center justify-center rounded-full transition-colors duration-300',
                        isDone ? 'bg-brand' : active ? 'bg-brand-soft' : 'bg-divider',
                      )}
                    >
                      {isDone && <Icon name="check" size={12} strokeWidth={3.5} color="#FFFFFF" />}
                      {active && <span className="spinner size-3 rounded-full border-2 border-brand-border border-t-brand" />}
                    </span>
                    <span className="flex flex-col gap-0.5">
                      <span className={cx('font-semibold', isDone || active ? 'text-ink' : 'text-muted')}>{s.label}</span>
                      <span className="text-xs text-muted">{s.note}</span>
                    </span>
                  </li>
                )
              })}
            </ol>
            {result && (
              <Link
                to={`/analyses/${result.analysisId}`}
                className="fu flex h-[46px] items-center justify-center gap-2 rounded-xl bg-panel text-sm font-semibold text-white no-underline hover:text-white"
              >
                {result.findingCount} koku bulundu · Sonuçları gör
                <Icon name="arrowRight" size={16} strokeWidth={2.2} />
              </Link>
            )}
          </Card>
          <section className="flex items-start gap-3.5 rounded-2xl bg-panel p-5 text-panel-text">
            <Icon name="shield" size={22} color="#B8F04A" className="flex-none" />
            <span className="text-[13px] leading-relaxed">
              <strong className="text-white">Güvenli analiz.</strong> Yüklenen kod sunucuda hiçbir zaman derlenmez veya çalıştırılmaz. Yalnızca okunur; zip içindeki dosya yolları
              kontrol edilir.
            </span>
          </section>
        </aside>
      </div>
    </>
  )
}
