import { SESSION_EXPIRED_EVENT, type Session } from '@/auth/session'
import type { AnalysisResult, AnalysisStep, AnalysisSummary, Project, ProjectSource, Role, SmellKind } from '@/domain/types'
import { ApiError, type WattSmellApi } from './types'

/** Sunucuyu beklerken ilerleme adımlarının kaç ms'de bir ilerleyeceği */
const STEP_MS = 700

/**
 * Gerçek sunucuya (server/, FastAPI) bağlanan API (Görev 21).
 *
 * Giriş / kayıt, Dashboard, Projelerim, Analiz Geçmişi, analiz başlatma, sonuç, yok sayma ve
 * düzelt / geri al / indir sunucuya gider. Sunucusu henüz yazılmamış kısımlar (geri bildirim,
 * puanlama, admin paneli, ölçümler) `yedek` ile, yani örnek veriyle çalışmaya devam eder.
 *
 * Sunucu alan adları Türkçedir (server/ozet.py); burada arayüzün türlerine çevrilir.
 *
 * `tokenAl`: giriş yapınca saklanan token'ı verir; her isteğe `Authorization` başlığıyla eklenir.
 */
export function createHttpApi(baseUrl: string, yedek: WattSmellApi, tokenAl: () => string | null = () => null): WattSmellApi {
  const kok = baseUrl.replace(/\/+$/, '')

  async function istek(yol: string, init: RequestInit = {}): Promise<Response> {
    const token = tokenAl()
    const headers = new Headers(init.headers)
    if (token) headers.set('Authorization', `Bearer ${token}`)
    let cevap: Response
    try {
      cevap = await fetch(`${kok}${yol}`, { ...init, headers })
    } catch {
      throw new ApiError('Sunucuya bağlanılamadı. Sunucunun çalıştığından emin olun.', 0)
    }
    if (!cevap.ok) {
      // Oturum geçersiz (süresi dolmuş, silinmiş hesap...): arayüz çıkış yapıp giriş sayfasına döner.
      if (cevap.status === 401 && token) window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
      throw new ApiError(await hataMesaji(cevap), cevap.status)
    }
    return cevap
  }

  const jsonGonder = (veri: unknown): RequestInit => ({
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(veri),
  })

  const json = async <T,>(yol: string, init?: RequestInit) => (await istek(yol, init)).json() as Promise<T>
  const uyari = (analysisId: string, findingId: string) =>
    `/api/analizler/${encodeURIComponent(analysisId)}/uyarilar/${encodeURIComponent(findingId)}`

  async function oturumAl(yol: string, veri: unknown): Promise<Session> {
    const { token, kullanici } = await json<SunucuOturumu>(yol, jsonGonder(veri))
    return {
      token,
      user: { id: String(kullanici.id), name: kullanici.ad, email: kullanici.eposta, role: kullanici.rol },
    }
  }

  return {
    ...yedek,
    isSample: false,

    async getDashboard() {
      const p = await json<SunucuPanosu>('/api/pano')
      return {
        stats: {
          projects: p.proje_sayisi,
          projectsThisMonth: p.bu_ay_proje,
          analyses: p.analiz_sayisi,
          analysesThisMonth: p.bu_ay_analiz,
          smells: p.koku_sayisi,
          smellsFixed: p.duzeltilen,
          // Geri bildirim henüz sunucuda saklanmıyor
          accuracy: null,
          feedbackCount: 0,
        },
        distribution: Object.entries(p.dagilim).map(([smell, count]) => ({ smell: smell as SmellKind, count })),
        recent: p.son_analizler.map(analizOzeti),
      }
    },

    async listProjects() {
      const projeler = await json<SunucuProjesi[]>('/api/projeler')
      return projeler.map(
        (p): Project => ({
          id: String(p.id),
          name: p.ad,
          source: p.kaynak,
          kind: kaynakTuru(p.kaynak_turu),
          languages: p.diller,
          analysisCount: p.analiz_sayisi,
          openSmells: p.acik_koku,
          status: 'done',
          lastAnalysisAt: p.son_analiz_tarihi,
          latestAnalysisId: p.son_analiz_id,
        }),
      )
    },

    async listHistoryProjects() {
      const projeler = await json<SunucuProjesi[]>('/api/projeler')
      return projeler.map((p) => p.ad)
    },

    async getHistory(project) {
      const liste = await json<SunucuAnalizOzeti[]>(`/api/analizler?proje=${encodeURIComponent(project)}`)
      return liste.map(analizOzeti)
    },

    login: (email, password) => oturumAl('/api/hesap/giris', { eposta: email.trim(), sifre: password }),

    register: (name, email, password) =>
      oturumAl('/api/hesap/kayit', { ad: name.trim(), eposta: email.trim(), sifre: password }),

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
            : jsonGonder({ url: req.source.url, dal: req.source.branch || 'main', kokular: req.smells })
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

/** server/ozet.py: AnalizOzeti */
interface SunucuAnalizOzeti {
  id: string
  proje: string
  sira: number
  kaynak_turu: string
  kaynak: string
  tarih: string
  uyari_sayisi: number
  duzeltilen: number
}

/** server/ozet.py: ProjeOzeti */
interface SunucuProjesi {
  id: number
  ad: string
  kaynak_turu: string
  kaynak: string
  diller: string[]
  analiz_sayisi: number
  acik_koku: number
  son_analiz_tarihi: string | null
  son_analiz_id: string | null
}

/** server/ozet.py: Pano */
interface SunucuPanosu {
  proje_sayisi: number
  bu_ay_proje: number
  analiz_sayisi: number
  bu_ay_analiz: number
  koku_sayisi: number
  duzeltilen: number
  dagilim: Record<string, number>
  son_analizler: SunucuAnalizOzeti[]
}

/** Sunucuda "yukleme" (zip ya da tek dosya) ve "github" var; arayüzde yükleme "zip" diye geçer. */
const kaynakTuru = (tur: string): ProjectSource => (tur === 'github' ? 'github' : 'zip')

const analizOzeti = (a: SunucuAnalizOzeti): AnalysisSummary => ({
  id: a.id,
  projectName: a.proje,
  source: kaynakTuru(a.kaynak_turu),
  sourceLabel: a.kaynak,
  version: `#${a.sira}`,
  createdAt: a.tarih,
  smellCount: a.uyari_sayisi,
  fixedCount: a.duzeltilen,
  status: 'done',
})

/** Sunucunun giriş / kayıt cevabı (server/hesap.py, OturumCevabi) */
interface SunucuOturumu {
  token: string
  kullanici: { id: number; ad: string; eposta: string; rol: Role }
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
    // Doğrulama hatası (422): [{ loc: ["body", "eposta"], msg: "..." }]
    if (Array.isArray(detail)) {
      const alan = String((detail[0] as { loc?: unknown[] })?.loc?.at(-1) ?? '')
      return DOGRULAMA_MESAJLARI[alan] ?? 'Gönderilen bilgiler geçersiz.'
    }
  } catch {
    // gövde JSON değil
  }
  return `Sunucu hatası (HTTP ${cevap.status}).`
}

const DOGRULAMA_MESAJLARI: Record<string, string> = {
  eposta: 'Geçerli bir e-posta adresi yaz.',
  sifre: 'Şifre 8 ile 128 karakter arasında olmalı.',
  ad: 'Adını ve soyadını yaz.',
}

/** Content-Disposition başlığından dosya adını okur: filename*=UTF-8''Senkronizasyon.kt */
function dosyaAdi(cevap: Response): string | null {
  const baslik = cevap.headers.get('Content-Disposition') ?? ''
  const m = /filename\*=UTF-8''([^;]+)/i.exec(baslik) ?? /filename="?([^";]+)"?/i.exec(baslik)
  return m ? decodeURIComponent(m[1]) : null
}
