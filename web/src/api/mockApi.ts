import { SMELLS } from '@/domain/smells'
import type { AnalysisResult, AnalysisStep, FalseDetail, User, Vote } from '@/domain/types'
import { fileName } from '@/lib/findings'
import { formatBytes } from '@/lib/format'
import * as data from './mockData'
import { ApiError, type WattSmellApi } from './types'

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms))
const LATENCY = 120
const STEP_MS = 900

/** Örnek veriyle çalışan, sunucusuz uygulama. Durum yalnızca bellekte tutulur. */
export function createMockApi(): WattSmellApi {
  const feedback = new Map<string, Vote>()
  const reasons = new Map<string, FalseDetail>()
  const ratings = new Map<string, { stars: number; comment: string }>()
  const applied = new Set<string>()
  const ignored = new Set<string>()
  const users = data.adminUsers.map((u) => ({ ...u }))
  const extraResults = new Map<string, AnalysisResult>()

  const resultFor = (id: string): AnalysisResult | undefined => {
    if (id === data.sampleResult.analysis_id) return data.sampleResult
    if (extraResults.has(id)) return extraResults.get(id)
    const summary =
      data.recentAnalyses.find((a) => a.id === id) ??
      Object.values(data.history)
        .flat()
        .find((a) => a.id === id)
    if (!summary || summary.status !== 'done') return undefined
    // Diğer analizler için örnek sonucun ilk N bulgusunu kullan.
    return {
      ...data.sampleResult,
      analysis_id: id,
      project: summary.projectName,
      created_at: summary.createdAt,
      findings: data.sampleResult.findings.slice(0, summary.smellCount ?? 0),
    }
  }

  const findingOf = (analysisId: string, findingId: string) => {
    const f = resultFor(analysisId)?.findings.find((x) => x.id === findingId)
    if (!f) throw new ApiError('Uyarı bulunamadı.', 404)
    return f
  }

  return {
    isSample: true,

    async login(email) {
      await wait(LATENCY * 3)
      const known = users.find((u) => u.email.toLowerCase() === email.trim().toLowerCase())
      const isAdmin = known ? known.role === 'admin' : email.trim().toLowerCase().startsWith('admin')
      const name = known?.name ?? email.split('@')[0]
      const user: User = { id: known?.id ?? `u_${email}`, name: capitalize(name), email: email.trim(), role: isAdmin ? 'admin' : 'user' }
      return { user, token: '' }
    },

    async register(name, email) {
      await wait(LATENCY * 3)
      if (users.some((u) => u.email.toLowerCase() === email.trim().toLowerCase())) {
        throw new ApiError('Bu e-posta ile kayıtlı bir hesap var.', 409)
      }
      // Yeni hesap her zaman "user" rolüyle açılır.
      return { user: { id: `u_${Date.now()}`, name: name.trim(), email: email.trim(), role: 'user' }, token: '' }
    },

    async requestPasswordReset() {
      await wait(LATENCY)
    },

    async resetPassword(token) {
      await wait(LATENCY)
      if (token === 'gecersiz') throw new ApiError('Bağlantı geçersiz ya da süresi dolmuş. Yeniden şifre sıfırlama iste.', 400)
    },

    async getDashboard() {
      await wait(LATENCY)
      return data.dashboard
    },

    async listProjects() {
      await wait(LATENCY)
      return data.projects
    },

    async latestAnalysisId() {
      return data.recentAnalyses.find((a) => a.status === 'done')?.id ?? null
    },

    async startAnalysis(req, onStep) {
      const sourceNote =
        req.source.kind === 'zip'
          ? `${req.source.file.name} · ${formatBytes(req.source.file.size)}`
          : `${req.source.url.replace(/^https:\/\//, '')} · ${req.source.branch || 'main'}`
      const result = data.sampleResult
      const steps: AnalysisStep[] = [
        { label: 'Dosya alındı', note: sourceNote },
        { label: 'Güvenlik kontrolü', note: 'Boyut sınırı ve zip yolları' },
        { label: 'Kod ayrıştırılıyor', note: `tree-sitter · ${result.files_scanned} Java/Kotlin dosyası` },
        { label: 'Kurallar çalışıyor', note: req.smells.map((s) => SMELLS[s].label).join(', ') },
        { label: 'Sonuçlar hazır', note: 'Düzeltme önerileri üretildi' },
      ]
      for (let i = 0; i <= steps.length; i++) {
        onStep(i, steps)
        if (i < steps.length) await wait(STEP_MS)
      }
      const findings = result.findings.filter((f) => req.smells.includes(f.smell))
      const id = `a_${Date.now()}`
      extraResults.set(id, { ...result, analysis_id: id, created_at: new Date().toISOString(), findings })
      return { analysisId: id, findingCount: findings.length }
    },

    async getAnalysis(id) {
      await wait(LATENCY)
      const r = resultFor(id)
      if (!r) throw new ApiError('Analiz bulunamadı.', 404)
      return r
    },

    async getFeedback(analysisId) {
      const prefix = `${analysisId}/`
      const own = <T,>(m: Map<string, T>) =>
        Object.fromEntries([...m].filter(([k]) => k.startsWith(prefix)).map(([k, v]) => [k.slice(prefix.length), v]))
      return { votes: own(feedback), reasons: own(reasons), rating: ratings.get(analysisId) ?? null }
    },

    async sendFeedback(analysisId, findingId, vote, detail) {
      const key = `${analysisId}/${findingId}`
      if (vote) feedback.set(key, vote)
      else feedback.delete(key)
      if (vote === 'down') reasons.set(key, { reason: detail?.reason ?? null, note: detail?.note.trim() ?? '' })
      else reasons.delete(key)
    },

    async rateAnalysis(analysisId, stars, comment) {
      await wait(LATENCY * 2)
      ratings.set(analysisId, { stars, comment })
    },

    async listIgnored(analysisId) {
      const prefix = `${analysisId}/`
      return [...ignored].filter((k) => k.startsWith(prefix)).map((k) => k.slice(prefix.length))
    },

    async setIgnored(analysisId, findingId, value) {
      findingOf(analysisId, findingId)
      const key = `${analysisId}/${findingId}`
      if (value) ignored.add(key)
      else ignored.delete(key)
    },

    async applyFix(analysisId, findingId) {
      if (!findingOf(analysisId, findingId).fix) throw new ApiError('Bu uyarı için düzeltme önerisi yok.', 400)
      await wait(LATENCY)
      applied.add(`${analysisId}/${findingId}`)
    },

    async undoFix(analysisId, findingId) {
      await wait(LATENCY)
      applied.delete(`${analysisId}/${findingId}`)
    },

    async downloadFixedFile(analysisId, findingId) {
      const f = findingOf(analysisId, findingId)
      if (f.after === null) throw new ApiError('Bu uyarı için düzeltme önerisi yok.', 404)
      // Gerçek sunucu tüm dosyayı döndürecek; örnek veride yalnızca düzeltilmiş parça var.
      return { blob: new Blob([f.after + '\n'], { type: 'text/plain;charset=utf-8' }), filename: fileName(f.file) }
    },

    async downloadAnalysisReport() {
      await wait(LATENCY)
      throw new ApiError('PDF rapor yalnızca sunucuya bağlıyken oluşturulabilir (örnek veri modu).', 501)
    },

    async downloadProjectReport() {
      await wait(LATENCY)
      throw new ApiError('PDF rapor yalnızca sunucuya bağlıyken oluşturulabilir (örnek veri modu).', 501)
    },

    async getMeasurements() {
      await wait(LATENCY)
      return { setup: data.measurementSetup, results: data.measurements }
    },

    async downloadMeasurementsCsv() {
      const header = 'koku,surum,min,q1,medyan,q3,max,tekrar,p_degeri'
      const rows = data.measurements.flatMap((m) => [
        [m.smell, 'kokulu', ...m.smelly, m.runsSmelly, m.pValue].join(','),
        [m.smell, 'temiz', ...m.clean, m.runsClean, m.pValue].join(','),
      ])
      return new Blob([[header, ...rows].join('\n') + '\n'], { type: 'text/csv;charset=utf-8' })
    },

    async listHistoryProjects() {
      return Object.keys(data.history)
    },

    async getHistory(project) {
      await wait(LATENCY)
      return data.history[project] ?? []
    },

    async getAdminOverview() {
      await wait(LATENCY)
      return data.adminOverview
    },

    async listAdminFeedback(filter = {}) {
      await wait(LATENCY)
      return data.adminFeedback.filter((g) => (!filter.smell || g.smell === filter.smell) && (!filter.vote || g.vote === filter.vote))
    },

    async listAdminRatings() {
      await wait(LATENCY)
      return data.adminRatings
    },

    async listUsers() {
      await wait(LATENCY)
      return users.map((u) => ({ ...u }))
    },

    async createUser(input) {
      await wait(LATENCY)
      const email = input.email.trim().toLowerCase()
      if (users.some((u) => u.email.toLowerCase() === email)) throw new ApiError('Bu e-posta ile kayıtlı bir hesap var.', 409)
      const u = {
        id: `u_${users.length + 1}_${Date.now()}`,
        name: input.name.trim(),
        email,
        role: input.role,
        active: true,
        projectCount: 0,
        analysisCount: 0,
        createdAt: new Date().toISOString(),
        lastLogin: null,
      }
      users.push(u)
      return { ...u }
    },

    async updateUser(userId, change) {
      await wait(LATENCY)
      const u = users.find((x) => x.id === userId)
      if (!u) throw new ApiError('Kullanıcı bulunamadı.', 404)
      const removesAdmin = u.role === 'admin' && u.active && (change.role === 'user' || change.active === false)
      if (removesAdmin && users.filter((x) => x.role === 'admin' && x.active).length <= 1) {
        throw new ApiError('Son aktif admin kaldırılamaz.', 400)
      }
      Object.assign(u, change)
      return { ...u }
    },
  }
}

function capitalize(s: string): string {
  return s.charAt(0).toLocaleUpperCase('tr-TR') + s.slice(1)
}

