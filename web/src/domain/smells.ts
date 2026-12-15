import type { Severity, SmellKind } from './types'

interface SmellMeta {
  /** Kısa ad: rozetler, filtreler */
  label: string
  /** Yeni analiz ekranındaki seçim adı */
  pickerLabel: string
  /** Dashboard dağılımındaki açıklayıcı ad */
  problem: string
  /** Düzeltme ekranındaki "Neden bu düzeltme?" açıklamasının ikinci yarısı */
  fixRationale: string
}

export const SMELL_ORDER: SmellKind[] = ['wakelock', 'location', 'sensor']

export const SMELLS: Record<SmellKind, SmellMeta> = {
  wakelock: {
    label: 'WakeLock',
    pickerLabel: 'WakeLock',
    problem: 'WakeLock bırakılmıyor',
    fixRationale:
      'Düzeltme, kilide zaman aşımı ekliyor ve bırakma işlemini finally bloğuna koyarak hata olsa bile kilidin açılmasını garanti ediyor.',
  },
  location: {
    label: 'Konum',
    pickerLabel: 'Konum takibi',
    problem: 'Konum takibi kapatılmıyor',
    fixRationale:
      'Düzeltme, bileşen kapanırken veya arka plana geçerken konum güncellemelerini kaldırıyor; GPS boşuna çalışmaya devam etmiyor.',
  },
  sensor: {
    label: 'Sensör',
    pickerLabel: 'Sensör dinleyicisi',
    problem: 'Sensör dinleyicisi kaldırılmıyor',
    fixRationale:
      'Düzeltme, ekran arka plana geçtiğinde dinleyiciyi kaldırıyor; sensör kimse kullanmazken okunmaya devam etmiyor.',
  },
}

export const SEVERITY_LABEL: Record<Severity, string> = {
  high: 'Yüksek',
  medium: 'Orta',
  low: 'Düşük',
}
