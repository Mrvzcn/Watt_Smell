import { useState } from 'react'
import { api } from '@/api'
import { Card, CardHeader, CardTitle, ErrorState, LoadingState, PageHeader, SampleBadge, SegmentedTabs } from '@/components/ui'
import { SMELLS } from '@/domain/smells'
import type { FiveNumber, SmellKind } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { downloadBlob } from '@/lib/download'
import { formatChange, formatNumber, formatPValue } from '@/lib/format'

const ALPHA = 0.05
const Y_MAX = 30

/**
 * Enerji ölçümleri. Site ölçüm yapmaz; Kişi 3'ün hazırladığı sonuçları (measure/ CSV) gösterir.
 */
export function MeasurementsPage() {
  const { data, error, loading, reload } = useAsync(() => api.getMeasurements(), [])
  const [smell, setSmell] = useState<SmellKind>('wakelock')

  const downloadCsv = async () => downloadBlob(await api.downloadMeasurementsCsv(), 'wattsmell-olcumler.csv')

  const cur = data?.results.find((r) => r.smell === smell) ?? data?.results[0]
  const yMax = data ? Math.max(Y_MAX, Math.ceil(Math.max(...data.results.flatMap((r) => [r.smelly[4], r.clean[4]])) / 10) * 10) : Y_MAX

  return (
    <>
      <PageHeader
        title="Enerji Ölçümleri"
        description="Kokulu ve temiz sürümlerin gerçek cihazdaki pil tüketimi."
        // Ölçümler henüz sunucuya bağlanmadı; sunucu açıkken de örnek veridir.
        actions={<SampleBadge>Örnek veri · gerçek ölçümler eklenecek</SampleBadge>}
      />

      {error && <ErrorState error={error} onRetry={reload} />}
      {loading && !data && <LoadingState />}

      {data && cur && (
        <>
          <div className="fu-quick d1 flex flex-wrap gap-3">
            <SetupItem label="Cihaz" value={data.setup.device ?? 'Belirlenecek'} />
            <SetupItem label="Bağlantı" value={data.setup.connection} />
            <SetupItem label="Senaryo" value={data.setup.scenario} />
            <SetupItem label="Tekrar" value={data.setup.repetitions} />
          </div>

          <div className="flex flex-wrap gap-4">
            <Card className="fu-quick d2 flex flex-[3_1_460px] flex-col gap-[18px] p-6">
              <CardHeader
                title="Tüketim dağılımı (mAh, batterystats tahmini)"
                action={
                  <SegmentedTabs
                    label="Koku"
                    size="sm"
                    tone="divider"
                    value={cur.smell}
                    onChange={setSmell}
                    options={data.results.map((r) => ({ id: r.smell, label: SMELLS[r.smell].label }))}
                  />
                }
              />
              <figure className="m-0 flex flex-col gap-[18px]" aria-label={`${SMELLS[cur.smell].label} için kutu grafiği`}>
                <div className="flex gap-3">
                  <div className="flex h-[280px] w-6 flex-col justify-between text-right text-xs text-muted" aria-hidden="true">
                    <span className="-translate-y-[7px]">{yMax}</span>
                    <span>{Math.round((yMax * 2) / 3)}</span>
                    <span>{Math.round(yMax / 3)}</span>
                    <span className="translate-y-[7px]">0</span>
                  </div>
                  <div className="relative flex h-[280px] flex-1 justify-around border-b border-l border-field">
                    <div className="absolute inset-x-0 top-1/3 border-t border-dashed border-divider" />
                    <div className="absolute inset-x-0 top-2/3 border-t border-dashed border-divider" />
                    <BoxPlot key={`${cur.smell}-s`} v={cur.smelly} yMax={yMax} color="#B83E0C" tint="#FDE7DC" label="Kokulu sürüm" />
                    <BoxPlot key={`${cur.smell}-c`} v={cur.clean} yMax={yMax} color="#0F7A4A" tint="#E3F4EA" label="Temiz sürüm" />
                  </div>
                </div>
                <figcaption className="flex justify-around pl-9 text-[13px] font-semibold">
                  <span className="text-high-strong">Kokulu sürüm</span>
                  <span className="text-brand-hover">Temiz sürüm</span>
                </figcaption>
              </figure>
            </Card>

            <section className="fu-quick d2 flex flex-[1_1_260px] flex-col gap-3.5 rounded-2xl bg-panel p-6 text-panel-text">
              <span className="text-[13px]">{SMELLS[cur.smell].label} için medyan fark</span>
              <span className="font-display text-[52px] leading-none font-bold text-lime">{formatChange(cur.clean[2] / cur.smelly[2] - 1)}</span>
              <span className="text-sm leading-relaxed">
                Mann-Whitney U testi: <strong className="text-white">p {formatPValue(cur.pValue)}</strong>.{' '}
                {cur.pValue < ALPHA ? 'Fark istatistiksel olarak anlamlı (α = 0,05).' : 'Fark istatistiksel olarak anlamlı değil (α = 0,05).'}
              </span>
              <div className="mt-auto border-t border-panel-line pt-3.5 text-xs leading-relaxed text-panel-muted">
                Ölçümler telefon şarja takılı değilken alınır. Batterystats değerleri tahmindir; karşılaştırma için kullanılır.
              </div>
            </section>
          </div>

          <Card className="px-2 pt-2 pb-1">
            <div className="flex flex-wrap items-center justify-between gap-3 px-4 pt-4 pb-2">
              <CardTitle>Sonuç tablosu</CardTitle>
              <button type="button" onClick={downloadCsv} className="border-none bg-transparent p-0 text-[13px] font-semibold text-brand hover:text-brand-hover">
                Ham veriyi indir (CSV)
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="data-table min-w-[640px]">
                <thead>
                  <tr>
                    <th scope="col" className="w-[22%]">Koku</th>
                    <th scope="col" className="w-[18%]">Kokulu medyan</th>
                    <th scope="col" className="w-[18%]">Temiz medyan</th>
                    <th scope="col" className="w-[14%]">Fark</th>
                    <th scope="col" className="w-[14%]">p değeri</th>
                    <th scope="col" className="w-[14%]">Tekrar</th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((r) => (
                    <tr key={r.smell}>
                      <th scope="row" className="font-semibold">
                        {SMELLS[r.smell].label}
                      </th>
                      <td>{formatNumber(r.smelly[2])} mAh</td>
                      <td>{formatNumber(r.clean[2])} mAh</td>
                      <td className="font-semibold text-brand-hover">{formatChange(r.clean[2] / r.smelly[2] - 1)}</td>
                      <td className="font-mono !text-[13px]">{formatPValue(r.pValue)}</td>
                      <td>
                        {r.runsSmelly} + {r.runsClean}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </>
  )
}

function SetupItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-[1_1_170px] flex-col gap-1 rounded-[14px] border border-line bg-white px-4 py-3.5">
      <span className="text-xs text-muted">{label}</span>
      <span className="text-[15px] font-semibold">{value}</span>
    </div>
  )
}

/** Tek kutu: bıyık (min–max), kutu (Q1–Q3), medyan çizgisi ve etiketi */
function BoxPlot({ v, yMax, color, tint, label }: { v: FiveNumber; yMax: number; color: string; tint: string; label: string }) {
  const pc = (x: number) => (x / yMax) * 100
  return (
    <div
      className="relative h-full w-24"
      role="img"
      aria-label={`${label}: en az ${formatNumber(v[0])}, medyan ${formatNumber(v[2])}, en çok ${formatNumber(v[4])} mAh`}
    >
      <div className="grow-y-fade absolute left-1/2 -ml-px w-0.5" style={{ background: color, bottom: `${pc(v[0])}%`, height: `${pc(v[4]) - pc(v[0])}%` }} />
      <div
        className="grow-y-fade absolute inset-x-3.5 box-border rounded-lg border-2"
        style={{ borderColor: color, background: tint, bottom: `${pc(v[1])}%`, height: `${pc(v[3]) - pc(v[1])}%`, animationDelay: '.15s' }}
      />
      <div className="absolute inset-x-3.5 h-[3px]" style={{ background: color, bottom: `calc(${pc(v[2])}% - 1px)` }} />
      <span className="absolute -right-11 text-xs font-semibold" style={{ color, bottom: `calc(${pc(v[2])}% - 8px)` }}>
        {formatNumber(v[2])}
      </span>
    </div>
  )
}
