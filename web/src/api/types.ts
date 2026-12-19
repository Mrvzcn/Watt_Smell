import type {
  AdminFeedback,
  AdminOverview,
  AdminRating,
  AdminUser,
  AnalysisFeedback,
  AnalysisResult,
  AnalysisSource,
  AnalysisStep,
  AnalysisSummary,
  Dashboard,
  FalseDetail,
  MeasurementResult,
  MeasurementSetup,
  Project,
  Role,
  SmellKind,
  Vote,
} from '@/domain/types'
import type { Session } from '@/auth/session'

export interface StartAnalysisRequest {
  source: AnalysisSource
  smells: SmellKind[]
}

export interface StartAnalysisResult {
  analysisId: string
  findingCount: number
}

/**
 * Arayüzün sunucudan beklediği her şey. Ekranlar yalnızca bu arayüzü bilir;
 * örnek veri (mockApi) ile gerçek sunucu (FastAPI) arasında geçiş tek satırdır.
 */
export interface WattSmellApi {
  /** true ise ekranlarda "Örnek veri" rozeti görünür */
  readonly isSample: boolean

  /** Giriş yapar; kullanıcı bilgisini ve sonraki isteklerde kullanılacak token'ı döndürür */
  login(email: string, password: string): Promise<Session>
  register(name: string, email: string, password: string): Promise<Session>
  /** Kayıtlıysa e-postaya sıfırlama bağlantısı gönderilir; cevap her durumda aynıdır */
  requestPasswordReset(email: string): Promise<void>
  /** E-postadaki bağlantının token'ı ile yeni şifreyi kaydeder */
  resetPassword(token: string, password: string): Promise<void>

  getDashboard(): Promise<Dashboard>
  listProjects(): Promise<Project[]>
  latestAnalysisId(): Promise<string | null>

  /** Adımları `onStep` ile bildirir; bitince sonuç kimliğini döndürür */
  startAnalysis(
    req: StartAnalysisRequest,
    onStep: (index: number, steps: AnalysisStep[]) => void,
  ): Promise<StartAnalysisResult>
  getAnalysis(id: string): Promise<AnalysisResult>
  /** Analizdeki oylar ve verilen puan (sayfa yenilenince geri yüklemek için) */
  getFeedback(analysisId: string): Promise<AnalysisFeedback>
  /** Uyarı doğru mu? `null` oyu geri alır. `detail` yalnızca "down" oyunda saklanır ("Neden yanlış?"). */
  sendFeedback(analysisId: string, findingId: string, vote: Vote | null, detail?: FalseDetail): Promise<void>
  /** 1–5 yıldız ve yorum; tekrar verilirse güncellenir */
  rateAnalysis(analysisId: string, stars: number, comment: string): Promise<void>

  /** Geliştiricinin yok saydığı uyarıların kimlikleri */
  listIgnored(analysisId: string): Promise<string[]>
  /** Uyarıyı yok sayar (`true`) veya yok saymayı geri alır (`false`) */
  setIgnored(analysisId: string, findingId: string, ignored: boolean): Promise<void>

  /** Düzeltmeyi uygular / geri alır (motordaki Command kalıbı) */
  applyFix(analysisId: string, findingId: string): Promise<void>
  undoFix(analysisId: string, findingId: string): Promise<void>
  downloadFixedFile(analysisId: string, findingId: string): Promise<{ blob: Blob; filename: string }>

  /** Tek analizin PDF raporu; `withCode` önce/sonra kod bölümünü ekler */
  downloadAnalysisReport(analysisId: string, withCode?: boolean): Promise<{ blob: Blob; filename: string }>
  /** Projenin PDF raporu: tüm sürümler + son analizin ayrıntısı */
  downloadProjectReport(project: string, withCode?: boolean): Promise<{ blob: Blob; filename: string }>

  getMeasurements(): Promise<{ setup: MeasurementSetup; results: MeasurementResult[] }>
  downloadMeasurementsCsv(): Promise<Blob>

  listHistoryProjects(): Promise<string[]>
  getHistory(project: string): Promise<AnalysisSummary[]>

  /* ---- Admin sayfaları (yalnızca admin; diğerleri 403 alır) ---- */
  getAdminOverview(): Promise<AdminOverview>
  /** Tüm kullanıcıların oyları, en yeni başta */
  listAdminFeedback(filter?: AdminFeedbackFilter): Promise<AdminFeedback[]>
  /** Analiz puanları ve yorumlar, en yeni başta */
  listAdminRatings(): Promise<AdminRating[]>
  listUsers(): Promise<AdminUser[]>
  /** Admin yeni hesap açar (admin dahil); aynı e-posta varsa 409 */
  createUser(input: NewUserInput): Promise<AdminUser>
  /** Rolü değiştirir ya da hesabı devre dışı bırakır; güncel kullanıcıyı döndürür */
  updateUser(userId: string, change: { role?: Role; active?: boolean }): Promise<AdminUser>
}

export interface NewUserInput {
  name: string
  email: string
  /** Geçici şifre (en az 8 karakter); kişiye iletilir */
  password: string
  role: Role
}

export interface AdminFeedbackFilter {
  smell?: SmellKind
  vote?: Vote
}

export class ApiError extends Error {
  readonly status: number
  constructor(message: string, status = 400) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}
