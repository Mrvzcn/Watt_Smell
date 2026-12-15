import type { AnalysisStatus } from '@/domain/types'
import { Pill } from './ui'

export function StatusPill({ status }: { status: AnalysisStatus }) {
  if (status === 'running')
    return (
      <Pill tone="warning" pulse>
        Analiz ediliyor
      </Pill>
    )
  if (status === 'failed') return <Pill tone="danger">Başarısız</Pill>
  return <Pill tone="success">Tamamlandı</Pill>
}
