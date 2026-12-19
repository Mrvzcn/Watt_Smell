/**
 * Örnek veri. Ekranlardaki sayılar tasarımdaki örneklerle aynıdır.
 * Sunucu bağlandığında bu dosya yalnızca testlerde ve çevrimdışı demoda kullanılır.
 */
import sample from '@docs/sample-result.json'
import type {
  AdminFeedback,
  AdminOverview,
  AdminRating,
  AdminUser,
  AnalysisResult,
  AnalysisSummary,
  Dashboard,
  MeasurementResult,
  MeasurementSetup,
  Project,
} from '@/domain/types'

export const sampleResult = sample as unknown as AnalysisResult

export const projects: Project[] = [
  {
    id: 'p_fittracker',
    name: 'FitTracker',
    source: 'github.com/ekip/fittracker',
    kind: 'github',
    languages: ['Kotlin', 'Android 14'],
    analysisCount: 6,
    openSmells: 6,
    status: 'done',
    lastAnalysisAt: '2026-12-14T23:12:00+03:00',
    latestAnalysisId: 'a_20261214_2312',
  },
  {
    id: 'p_sensordemo',
    name: 'SensorDemo',
    source: 'github.com/merve/sensor-demo',
    kind: 'github',
    languages: ['Kotlin'],
    analysisCount: 4,
    openSmells: 3,
    status: 'done',
    lastAnalysisAt: '2026-12-12T16:40:00+03:00',
    latestAnalysisId: 'a_121',
  },
  {
    id: 'p_konumnotlari',
    name: 'KonumNotlari',
    source: 'konum-notlari.zip',
    kind: 'zip',
    languages: ['Java'],
    analysisCount: 1,
    openSmells: 0,
    status: 'running',
    lastAnalysisAt: null,
    latestAnalysisId: null,
  },
  {
    id: 'p_wakelockornek',
    name: 'WakeLockOrnek',
    source: 'wakelock-ornek.zip',
    kind: 'zip',
    languages: ['Java', 'Kotlin'],
    analysisCount: 3,
    openSmells: 2,
    status: 'done',
    lastAnalysisAt: '2026-12-10T11:05:00+03:00',
    latestAnalysisId: 'a_118',
  },
  {
    id: 'p_podcast',
    name: 'PodcastPlayer',
    source: 'github.com/acik-kaynak/podcast',
    kind: 'github',
    languages: ['Kotlin', 'Java'],
    analysisCount: 2,
    openSmells: 0,
    status: 'done',
    lastAnalysisAt: '2026-12-02T09:30:00+03:00',
    latestAnalysisId: 'a_110',
  },
]

export const recentAnalyses: AnalysisSummary[] = [
  { id: 'a_20261214_2312', projectName: 'FitTracker', source: 'github', createdAt: '2026-12-14T23:12:00+03:00', smellCount: 6, status: 'done' },
  { id: 'a_122', projectName: 'KonumNotlari', source: 'zip', createdAt: '2026-12-14T22:50:00+03:00', smellCount: null, status: 'running' },
  { id: 'a_121', projectName: 'SensorDemo', source: 'github', createdAt: '2026-12-12T16:40:00+03:00', smellCount: 3, status: 'done' },
  { id: 'a_118', projectName: 'WakeLockOrnek', source: 'zip', createdAt: '2026-12-10T11:05:00+03:00', smellCount: 2, status: 'done' },
]

export const dashboard: Dashboard = {
  stats: {
    projects: 12,
    projectsThisMonth: 2,
    analyses: 38,
    analysesThisMonth: 9,
    smells: 146,
    smellsFixed: 54,
    accuracy: 0.87,
    feedbackCount: 212,
  },
  distribution: [
    { smell: 'wakelock', count: 64 },
    { smell: 'location', count: 51 },
    { smell: 'sensor', count: 31 },
  ],
  recent: recentAnalyses,
}

/** Proje adına göre sürüm geçmişi (en yeni önce) */
export const history: Record<string, AnalysisSummary[]> = {
  FitTracker: [
    { id: 'a_20261214_2312', projectName: 'FitTracker', version: 'v1.3', source: 'github', sourceLabel: 'GitHub · main', createdAt: '2026-12-14T23:12:00+03:00', smellCount: 3, fixedCount: 4, status: 'done' },
    { id: 'a_116', projectName: 'FitTracker', version: 'v1.2', source: 'github', sourceLabel: 'GitHub · main', createdAt: '2026-12-11T18:40:00+03:00', smellCount: 7, fixedCount: 2, status: 'done' },
    { id: 'a_112', projectName: 'FitTracker', version: 'v1.1', source: 'zip', sourceLabel: 'Zip', createdAt: '2026-12-07T14:05:00+03:00', smellCount: 9, fixedCount: 3, status: 'done' },
    { id: 'a_108', projectName: 'FitTracker', version: 'v1.0', source: 'zip', sourceLabel: 'Zip', createdAt: '2026-12-02T10:22:00+03:00', smellCount: 12, fixedCount: null, status: 'done' },
  ],
  SensorDemo: [
    { id: 'a_121', projectName: 'SensorDemo', version: 'v0.3', source: 'github', sourceLabel: 'GitHub · main', createdAt: '2026-12-12T16:40:00+03:00', smellCount: 3, fixedCount: 1, status: 'done' },
    { id: 'a_117', projectName: 'SensorDemo', version: 'v0.2', source: 'github', sourceLabel: 'GitHub · main', createdAt: '2026-12-09T12:10:00+03:00', smellCount: 4, fixedCount: 2, status: 'done' },
    { id: 'a_109', projectName: 'SensorDemo', version: 'v0.1', source: 'github', sourceLabel: 'GitHub · main', createdAt: '2026-12-03T15:00:00+03:00', smellCount: 6, fixedCount: null, status: 'done' },
  ],
  WakeLockOrnek: [
    { id: 'a_118', projectName: 'WakeLockOrnek', version: 'v2', source: 'zip', sourceLabel: 'Zip', createdAt: '2026-12-10T11:05:00+03:00', smellCount: 2, fixedCount: 1, status: 'done' },
    { id: 'a_111', projectName: 'WakeLockOrnek', version: 'v1', source: 'zip', sourceLabel: 'Zip', createdAt: '2026-12-05T17:45:00+03:00', smellCount: 3, fixedCount: null, status: 'done' },
  ],
}

export const measurementSetup: MeasurementSetup = {
  device: null,
  connection: 'adb · Wi-Fi (kablosuz)',
  scenario: 'UI Automator · 5 dk ekran kapalı',
  repetitions: '15 / sürüm, rastgele sıra',
}

export const measurements: MeasurementResult[] = [
  { smell: 'wakelock', smelly: [15.9, 17.2, 18.4, 19.6, 21.3], clean: [9.8, 10.6, 11.2, 11.9, 12.8], pValue: 0.0004, runsSmelly: 15, runsClean: 15 },
  { smell: 'location', smelly: [20.5, 22.8, 24.1, 25.3, 27.6], clean: [11.1, 12.2, 13.0, 13.9, 15.2], pValue: 0.0002, runsSmelly: 15, runsClean: 15 },
  { smell: 'sensor', smelly: [8.1, 9.0, 9.6, 10.3, 11.4], clean: [4.9, 5.5, 5.9, 6.4, 7.2], pValue: 0.002, runsSmelly: 15, runsClean: 15 },
]

export const adminUsers: AdminUser[] = [
  { id: 'u_1', name: 'Merve', email: 'merve@ornek.edu.tr', role: 'admin', projectCount: 5, analysisCount: 14, createdAt: '2026-10-02T09:00:00Z', lastLogin: '2026-12-17T20:10:00Z', active: true },
  { id: 'u_2', name: '[Ekip üyesi 1]', email: 'uye1@ornek.edu.tr', role: 'admin', projectCount: 4, analysisCount: 11, createdAt: '2026-10-02T09:05:00Z', lastLogin: '2026-12-17T18:47:00Z', active: true },
  { id: 'u_3', name: '[Ekip üyesi 2]', email: 'uye2@ornek.edu.tr', role: 'admin', projectCount: 3, analysisCount: 9, createdAt: '2026-10-02T09:10:00Z', lastLogin: '2026-12-16T13:02:00Z', active: true },
  { id: 'u_4', name: 'Test kullanıcısı', email: 'test@ornek.edu.tr', role: 'user', projectCount: 2, analysisCount: 4, createdAt: '2026-11-20T12:00:00Z', lastLogin: '2026-12-12T10:00:00Z', active: true },
  { id: 'u_5', name: 'Demo hesabı', email: 'demo@ornek.edu.tr', role: 'user', projectCount: 1, analysisCount: 1, createdAt: '2026-11-28T12:00:00Z', lastLogin: null, active: false },
]

export const adminOverview: AdminOverview = {
  stats: { users: 24, analyses: 112, falsePositiveRate: 0.13, satisfaction: 4.3, ratingCount: 38 },
  ruleAccuracy: [
    { smell: 'wakelock', accuracy: 0.91, votes: 98, reasons: { baska_yerde: 6, bilincli: 1, yanlis_okuma: 1, diger: 0, belirtilmedi: 1 } },
    { smell: 'location', accuracy: 0.84, votes: 63, reasons: { baska_yerde: 5, bilincli: 3, yanlis_okuma: 1, diger: 0, belirtilmedi: 1 } },
    { smell: 'sensor', accuracy: 0.86, votes: 51, reasons: { baska_yerde: 2, bilincli: 4, yanlis_okuma: 0, diger: 1, belirtilmedi: 0 } },
  ],
}

export const adminFeedback: AdminFeedback[] = [
  { analysisId: 'a_8f3c', findingId: 'f2', at: '2026-12-17T19:40:00Z', userName: 'Test kullanıcısı', userEmail: 'test@ornek.edu.tr', project: 'PodcastPlayer', smell: 'location', ruleId: 'LOC001', file: 'app/src/main/java/com/podcast/KonumServisi.kt', line: 42, vote: 'down', reason: 'baska_yerde', note: 'Güncellemeler PlayerActivity.onStop içinde durduruluyor.' },
  { analysisId: 'a_8f3c', findingId: 'f1', at: '2026-12-17T19:38:00Z', userName: 'Test kullanıcısı', userEmail: 'test@ornek.edu.tr', project: 'PodcastPlayer', smell: 'wakelock', ruleId: 'WL001', file: 'app/src/main/java/com/podcast/Indirici.kt', line: 18, vote: 'up', reason: null, note: '' },
  { analysisId: 'a_77b1', findingId: 'f3', at: '2026-12-16T11:05:00Z', userName: 'Merve', userEmail: 'merve@ornek.edu.tr', project: 'FitTracker', smell: 'sensor', ruleId: 'SEN001', file: 'app/src/main/java/com/fit/AdimSayar.kt', line: 27, vote: 'down', reason: 'bilincli', note: 'Adım sayar arka planda çalışmalı.' },
  { analysisId: 'a_77b1', findingId: 'f1', at: '2026-12-16T11:02:00Z', userName: 'Merve', userEmail: 'merve@ornek.edu.tr', project: 'FitTracker', smell: 'wakelock', ruleId: 'WL001', file: 'app/src/main/java/com/fit/Senkron.kt', line: 55, vote: 'up', reason: null, note: '' },
]

export const adminRatings: AdminRating[] = [
  { analysisId: 'a_77b1', at: '2026-12-17T08:00:00Z', userName: 'Merve', userEmail: 'merve@ornek.edu.tr', project: 'FitTracker', stars: 5, comment: 'Önce/sonra görünümü çok net, düzeltmeyi direkt uyguladım.' },
  { analysisId: 'a_8f3c', at: '2026-12-02T15:30:00Z', userName: 'Test kullanıcısı', userEmail: 'test@ornek.edu.tr', project: 'PodcastPlayer', stars: 3, comment: 'Konum uyarısı yanlıştı, güncellemeler başka sınıfta durduruluyor.' },
]
