import type { Severity, SmellKind } from './types'

interface SmellMeta {
  /** Kısa ad: rozetler, filtreler */
  label: string
  /** Yeni analiz ekranındaki seçim adı */
  pickerLabel: string
  /** Dashboard dağılımındaki açıklayıcı ad */
  problem: string
  /** Motordaki kural (Strategy) sınıfının adı */
  rule: string
  /** Kaynağı açan çağrılar: uyarının işaret ettiği satırı bulmak için */
  openers: string[]
  /** Düzeltme ekranındaki "Neden bu düzeltme?" açıklamasının ikinci yarısı */
  fixRationale: string
}

export const SMELL_ORDER: SmellKind[] = ['WakeLock', 'Location', 'Sensor']

export const SMELLS: Record<SmellKind, SmellMeta> = {
  WakeLock: {
    label: 'WakeLock',
    pickerLabel: 'WakeLock',
    problem: 'WakeLock bırakılmıyor',
    rule: 'WakeLockNotReleased',
    openers: ['acquire('],
    fixRationale:
      'Düzeltme, kilide zaman aşımı ekliyor ve bırakma işlemini finally bloğuna koyarak hata olsa bile kilidin açılmasını garanti ediyor.',
  },
  Location: {
    label: 'Konum',
    pickerLabel: 'Konum takibi',
    problem: 'Konum takibi kapatılmıyor',
    rule: 'LocationUpdatesNotRemoved',
    openers: ['requestLocationUpdates('],
    fixRationale:
      'Düzeltme, bileşen kapanırken veya arka plana geçerken konum güncellemelerini kaldırıyor; GPS boşuna çalışmaya devam etmiyor.',
  },
  Sensor: {
    label: 'Sensör',
    pickerLabel: 'Sensör dinleyicisi',
    problem: 'Sensör dinleyicisi kaldırılmıyor',
    rule: 'SensorListenerNotUnregistered',
    openers: ['registerListener('],
    fixRationale:
      'Düzeltme, ekran arka plana geçtiğinde dinleyiciyi kaldırıyor; sensör kimse kullanmazken okunmaya devam etmiyor.',
  },
}

export const SEVERITY_LABEL: Record<Severity, string> = {
  high: 'Yüksek',
  medium: 'Orta',
  suspicious: 'Şüpheli',
}
