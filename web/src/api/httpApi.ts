import type { AnalysisResult, AnalysisStep } from '@/domain/types'
import { ApiError, type WattSmellApi } from './types'

/** Sunucuyu beklerken ilerleme adımlarının kaç ms'de bir ilerleyeceği */
const STEP_MS = 700

/**
 * Gerçek sunucuya (server/, FastAPI) bağlanan API (Görev 21).
 *
 * Analiz başlatma, sonuç, yok sayma ve düzelt / geri al / indir sunucuya gider.
 * Sunucusu henüz yazılmamış ekranlar (giriş, geçmiş, panolar, geri bildirim,
 * ölçümler) `yedek` ile, yani örnek veriyle çalışmaya devam eder; bunlar
 * veritabanı görevinde ve Görev 26'da sunucuya taşınacak.
 */
export function createHttpApi(baseUrl: string, yedek: WattSmellApi): WattSmellApi {
  const kok = baseUrl.replace(/\/+$/, '')

  async function istek(yol: string, init?: RequestInit): Promise<Response> {
    let cevap: Response
    try {
      cevap = await fetch(`${kok}${yol}`, init)
    } catch {
      throw new ApiError('Sunucuya bağlanılamadı. Sunucunun çalıştığından emin olun.', 0)
    }
    if (!cevap.ok) throw new ApiError(await hataMesaji(cevap), cevap.status)
    return cevap
  }

  const json = async <T,>(yol: string, init?: RequestInit) => (await istek(yol, init)).json() as Promise<T>
  const uyari = (analysisId: string, findingId: string) =>
    `/api/analizler/${encodeURIComponent(analysisId)}/uyarilar/${encodeURIComponent(findingId)}`

  return {
    ...yedek,

    async latestAnalysisId() {
      const { analysis_id } = await json<{ analysis_id: string | null }>('/api/analizler/son')
      return analysis_id
    },

    async startAnalysis(req, onStep) {
      const kaynakNotu =
        req.source.kind === 'zip' ? req.source.file.name : `${req.source.url.replace(/^https:\/\//, '')} · ${req.source.branch}`
      const steps: AnalysisStep[] = [
        { label: 'Dosya alındı', note: kaynakNotu },
        { label: 'Güvenlik kontrolü', note: 'Boyut sınırı ve zip yolları' },
        { label: 'Kod ayrıştırılıyor', note: 'tree-sitter · Java/Kotlin dosyaları' },
        { label: 'Kurallar çalışıyor', note: 'WakeLock, Konum, Sensör' },
        { label: 'Sonuçlar hazır', note: 'Düzeltme önerileri üretildi' },
      ]

      // Sunucu tek seferde cevap verir; beklerken adımları son adımdan önceye kadar ilerlet.
      let adim = 0
      onStep(adim, steps)
      const zamanlayici = setInterval(() => {
        if (adim < steps.length - 1) onStep(++adim, steps)
      }, STEP_MS)

      try {
        const init: RequestInit =
          req.source.kind === 'zip'
            ? { method: 'POST', body: formData(req.source.file, req.smells) }
            : {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: req.source.url, dal: req.source.branch || 'main', kokular: req.smells }),
              }
        const yol = req.source.kind === 'zip' ? '/api/analizler' : '/api/analizler/github'
        const sonuc = await json<AnalysisResult>(yol, init)

        const bitti = steps.map((s, i) =>
          i === 2 ? { ...s, note: `tree-sitter · ${sonuc.files_scanned} Java/Kotlin dosyası` } : s,
        )
        onStep(steps.length, bitti)
        return { analysisId: sonuc.analysis_id, findingCount: sonuc.findings.length }
      } finally {
        clearInterval(zamanlayici)
      }
    },

    getAnalysis: (id) => json<AnalysisResult>(`/api/analizler/${encodeURIComponent(id)}`),

    listIgnored: (analysisId) => json<string[]>(`/api/analizler/${encodeURIComponent(analysisId)}/yok-sayilanlar`),

    async setIgnored(analysisId, findingId, ignored) {
      await istek(`${uyari(analysisId, findingId)}/yok-say`, { method: ignored ? 'PUT' : 'DELETE' })
    },

    async applyFix(analysisId, findingId) {
      await istek(`${uyari(analysisId, findingId)}/duzeltme`, { method: 'POST' })
    },

    async undoFix(analysisId, findingId) {
      await istek(`${uyari(analysisId, findingId)}/duzeltme`, { method: 'DELETE' })
    },

    async downloadFixedFile(analysisId, findingId) {
      const cevap = await istek(`${uyari(analysisId, findingId)}/duzeltilmis-dosya`)
      return { blob: await cevap.blob(), filename: dosyaAdi(cevap) ?? 'duzeltilmis.txt' }
    },
  }
}

function formData(file: File, smells: string[]): FormData {
  const fd = new FormData()
  fd.append('dosya', file)
  for (const s of smells) fd.append('kokular', s)
  return fd
}

/** FastAPI hataları `{"detail": "..."}` biçimindedir; doğrulama hatalarında detail bir listedir. */
async function hataMesaji(cevap: Response): Promise<string> {
  try {
    const govde: unknown = await cevap.json()
    const detail = (govde as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
  } catch {
    // gövde JSON değil
  }
  return `Sunucu hatası (HTTP ${cevap.status}).`
}

/** Content-Disposition başlığından dosya adını okur: filename*=UTF-8''Senkronizasyon.kt */
function dosyaAdi(cevap: Response): string | null {
  const baslik = cevap.headers.get('Content-Disposition') ?? ''
  const m = /filename\*=UTF-8''([^;]+)/i.exec(baslik) ?? /filename="?([^";]+)"?/i.exec(baslik)
  return m ? decodeURIComponent(m[1]) : null
}
