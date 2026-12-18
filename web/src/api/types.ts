import type {
  AdminOverview,
  AdminUser,
  AnalysisResult,
  AnalysisSource,
  AnalysisStep,
  AnalysisSummary,
  Dashboard,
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

  getDashboard(): Promise<Dashboard>
  listProjects(): Promise<Project[]>
  latestAnalysisId(): Promise<string | null>

  /** Adımları `onStep` ile bildirir; bitince sonuç kimliğini döndürür */
  startAnalysis(
    req: StartAnalysisRequest,
    onStep: (index: number, steps: AnalysisStep[]) => void,
  ): Promise<StartAnalysisResult>
  getAnalysis(id: string): Promise<AnalysisResult>
  sendFeedback(analysisId: string, findingId: string, vote: Vote | null): Promise<void>
  rateAnalysis(analysisId: string, stars: number, comment: string): Promise<void>

  /** Geliştiricinin yok saydığı uyarıların kimlikleri */
  listIgnored(analysisId: string): Promise<string[]>
  /** Uyarıyı yok sayar (`true`) veya yok saymayı geri alır (`false`) */
  setIgnored(analysisId: string, findingId: string, ignored: boolean): Promise<void>

  /** Düzeltmeyi uygular / geri alır (motordaki Command kalıbı) */
  applyFix(analysisId: string, findingId: string): Promise<void>
  undoFix(analysisId: string, findingId: string): Promise<void>
  downloadFixedFile(analysisId: string, findingId: string): Promise<{ blob: Blob; filename: string }>

  getMeasurements(): Promise<{ setup: MeasurementSetup; results: MeasurementResult[] }>
  downloadMeasurementsCsv(): Promise<Blob>

  listHistoryProjects(): Promise<string[]>
  getHistory(project: string): Promise<AnalysisSummary[]>

  getAdminOverview(): Promise<AdminOverview>
  listUsers(): Promise<AdminUser[]>
  setUserRole(userId: string, role: Role): Promise<void>
}

export class ApiError extends Error {
  readonly status: number
  constructor(message: string, status = 400) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}
