import { Navigate } from 'react-router'
import { api } from '@/api'
import { ErrorState, LoadingState } from '@/components/ui'
import { useAsync } from '@/hooks/useAsync'

/**
 * Menüdeki "Analiz Sonuçları" ve "Otomatik Düzeltme" belirli bir analize bağlı değildir;
 * en son tamamlanan analize (düzeltmede ilk uyarısına) yönlendirir.
 */
export function LatestAnalysisRedirect({ to }: { to: 'results' | 'fix' }) {
  const { data, error, loading } = useAsync(async () => {
    const id = await api.latestAnalysisId()
    if (!id) return null
    if (to === 'results') return `/analyses/${id}`
    const r = await api.getAnalysis(id)
    return r.findings[0] ? `/analyses/${id}/fix/${r.findings[0].id}` : `/analyses/${id}`
  }, [to])

  if (error) return <ErrorState error={error} />
  if (loading) return <LoadingState />
  return <Navigate to={data ?? '/analyses/new'} replace />
}
