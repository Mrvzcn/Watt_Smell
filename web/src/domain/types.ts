/**
 * Motor ile site arasındaki ortak veri biçimi (Görev 8).
 * Kaynak: docs/sample-result.json. Alan eklemek veya değiştirmek için ekipte anlaşın.
 */
export type SmellKind = 'WakeLock' | 'Location' | 'Sensor'
/**
 * `suspicious`: kesin hata değil, bilinçli kullanım olabilir (navigasyon, adım sayar gibi).
 * Site bunları "Şüpheli" diye gösterir ve geliştiricinin yok saymasına izin verir.
 */
export type Severity = 'high' | 'medium' | 'suspicious'

export interface Finding {
  id: string
  smell: SmellKind
  severity: Severity
  /** Proje köküne göre dosya yolu */
  file: string
  /** Uyarının işaret ettiği satır (1'den başlar) */
  line: number
  message: string
  /** Düzeltmeden önceki kod parçası (satırlar \n ile ayrılır) */
  before: string
  /** Önerilen düzeltilmiş kod parçası */
  after: string
}

export interface AnalysisResult {
  analysis_id: string
  project: string
  /** ISO 8601 */
  created_at: string
  files_scanned: number
  /** İsteğe bağlı öneri: analiz süresi. Motor üretirse ekranda gösterilir. */
  duration_ms?: number
  findings: Finding[]
}

export type Role = 'user' | 'admin'

export interface User {
  id: string
  name: string
  email: string
  role: Role
}

export type ProjectSource = 'github' | 'zip'
export type AnalysisStatus = 'done' | 'running' | 'failed'

export interface Project {
  id: string
  name: string
  /** GitHub adresi veya zip dosya adı */
  source: string
  kind: ProjectSource
  languages: string[]
  analysisCount: number
  openSmells: number
  status: AnalysisStatus
  lastAnalysisAt: string | null
  latestAnalysisId: string | null
}

export interface AnalysisSummary {
  id: string
  projectName: string
  source: ProjectSource
  /** Örn. "GitHub · main" */
  sourceLabel?: string
  version?: string
  createdAt: string
  smellCount: number | null
  fixedCount?: number | null
  status: AnalysisStatus
}

export type Vote = 'up' | 'down'

/** Beş sayı özeti: en küçük, 1. çeyrek, medyan, 3. çeyrek, en büyük (mAh) */
export type FiveNumber = [number, number, number, number, number]

export interface MeasurementResult {
  smell: SmellKind
  smelly: FiveNumber
  clean: FiveNumber
  /** Mann-Whitney U testi p değeri */
  pValue: number
  runsSmelly: number
  runsClean: number
}

export interface MeasurementSetup {
  device: string | null
  connection: string
  scenario: string
  repetitions: string
}

export interface Dashboard {
  stats: {
    projects: number
    projectsThisMonth: number
    analyses: number
    analysesThisMonth: number
    smells: number
    smellsFixed: number
    accuracy: number
    feedbackCount: number
  }
  distribution: { smell: SmellKind; count: number }[]
  recent: AnalysisSummary[]
}

export interface AdminUser extends User {
  projectCount: number
  lastLogin: string
  active: boolean
}

export interface AdminOverview {
  stats: { users: number; analyses: number; falsePositiveRate: number; satisfaction: number }
  ruleAccuracy: { smell: SmellKind; accuracy: number; votes: number }[]
  comments: { project: string; stars: number; text: string; at: string }[]
}

export type AnalysisSource =
  | { kind: 'zip'; file: File }
  | { kind: 'github'; url: string; branch: string }

export interface AnalysisStep {
  label: string
  note: string
}
