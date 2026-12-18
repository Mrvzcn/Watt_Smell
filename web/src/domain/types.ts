/**
 * Motor ile site arasındaki ortak veri biçimi, sürüm 1.0.
 * Kesin tanım: docs/veri-bicimi.md ve docs/result.schema.json. Örnek: docs/sample-result.json.
 * Biçim yalnızca PR ile ve K1 + K2 onayıyla değişir; schema_version artırılır.
 */
export type SmellKind = 'wakelock' | 'location' | 'sensor'
export type Severity = 'high' | 'medium' | 'low'
/** `suspicious`: bilinçli olabilecek kullanım (navigasyon, adım sayar). Sitede "Şüpheli" etiketi ve "yok say" seçeneği. */
export type FindingStatus = 'confirmed' | 'suspicious'
export type Language = 'java' | 'kotlin'

/** Düzeltme uygulanınca `after` ile değiştirilecek satırlar (1'den başlar) */
export interface FixRange {
  start_line: number
  end_line: number
}

export interface Finding {
  /** "f1", "f2"… analiz içinde sıra numarası */
  id: string
  smell: SmellKind
  /** Bulguyu üreten kural sınıfı, örn. WakeLockNotReleased */
  rule_id: string
  severity: Severity
  status: FindingStatus
  /** Proje köküne göre yol, / ile ayrılır */
  file: string
  language: Language
  /** Sorunun başladığı satır (1'den başlar) */
  line: number
  /** Sorunun bittiği satır (≥ line) */
  end_line: number
  message: string
  /** Sorunlu kod. Düzeltme varsa fix aralığının, yoksa line–end_line aralığının satırları. */
  before: string
  /** Önerilen kod; düzeltme yoksa null (fix de null olur) */
  after: string | null
  fix: FixRange | null
}

export interface AnalysisError {
  file: string
  message: string
}

export interface AnalysisResult {
  schema_version: '1.0'
  analysis_id: string
  project: string
  /** ISO 8601, saat dilimiyle */
  created_at: string
  engine_version: string
  files_scanned: number
  duration_ms: number
  findings: Finding[]
  /** Okunamayan dosyalar */
  errors: AnalysisError[]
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

export interface Rating {
  stars: number
  comment: string
}

/** "Neden yanlış?" seçenekleri (server/geri_bildirim.py: Neden ile aynı) */
export type FalseReason = 'baska_yerde' | 'bilincli' | 'yanlis_okuma' | 'diger'

/** Yanlış alarm oyuna eklenen neden ve isteğe bağlı açıklama */
export interface FalseDetail {
  reason: FalseReason | null
  note: string
}

/** Bir analize verilen geri bildirim: uyarı oyları, yanlış nedenleri ve analiz puanı */
export interface AnalysisFeedback {
  votes: Record<string, Vote>
  /** Yalnızca "down" oyları için */
  reasons: Record<string, FalseDetail>
  rating: Rating | null
}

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
    /** Geri bildirimlere göre uyarı doğruluğu (0–1); henüz geri bildirim yoksa null */
    accuracy: number | null
    feedbackCount: number
  }
  distribution: { smell: SmellKind; count: number }[]
  recent: AnalysisSummary[]
}

export interface AdminUser extends User {
  projectCount: number
  analysisCount: number
  /** ISO tarih */
  createdAt: string
  /** ISO tarih; hiç giriş yapmadıysa null */
  lastLogin: string | null
  active: boolean
}

export interface AdminOverview {
  stats: {
    users: number
    analyses: number
    /** Yanlış oyları / tüm oylar; henüz oy yoksa null */
    falsePositiveRate: number | null
    /** Ortalama yıldız; henüz puan yoksa null */
    satisfaction: number | null
    ratingCount: number
  }
  ruleAccuracy: {
    smell: SmellKind
    accuracy: number | null
    votes: number
    /** Yanlış oylarının nedenlere dağılımı; neden seçilmeyenler "belirtilmedi" */
    reasons: Record<FalseReason | 'belirtilmedi', number>
  }[]
}

/** Geri Bildirimler sayfasındaki tablonun bir satırı */
export interface AdminFeedback {
  analysisId: string
  findingId: string
  at: string
  userName: string
  userEmail: string
  project: string
  smell: SmellKind
  ruleId: string
  file: string
  line: number
  vote: Vote
  reason: FalseReason | null
  note: string
}

/** Geri Bildirimler sayfası: analiz değerlendirmeleri (yıldız ve yorum) */
export interface AdminRating {
  analysisId: string
  at: string
  userName: string
  userEmail: string
  project: string
  stars: number
  comment: string
}

export type AnalysisSource =
  | { kind: 'zip'; file: File }
  | { kind: 'github'; url: string; branch: string }

export interface AnalysisStep {
  label: string
  note: string
}
