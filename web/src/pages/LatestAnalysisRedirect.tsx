import { Navigate } from 'react-router'
import { api } from '@/api'
import { ErrorState, LoadingState } from '@/components/ui'
import { useAsync } from '@/hooks/useAsync'

/**
 * Menüdeki "Analiz Sonuçları" belirli bir analize bağlı değildir; kullanıcının en son
 * analizine yönlendirir. Hiç analizi yoksa Yeni Analiz sayfasına gider.
 * (Otomatik Düzeltme menüde yok: her düzeltme bir uyarıya aittir, sonuç sayfasından açılır.)
 */
export function LatestAnalysisRedirect() {
  const { data, error, loading } = useAsync(async () => {
    const id = await api.latestAnalysisId()
    return id ? `/analyses/${id}` : null
  }, [])

  if (error) return <ErrorState error={error} />
  if (loading) return <LoadingState />
  return <Navigate to={data ?? '/analyses/new'} replace />
}
