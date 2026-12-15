import { useCallback, useEffect, useRef, useState, type DependencyList } from 'react'

export interface AsyncState<T> {
  data?: T
  error?: Error
  loading: boolean
  reload: () => void
}

/** Bir Promise döndüren fonksiyonu çalıştırır; bağımlılıklar değişince yeniden çalıştırır. */
export function useAsync<T>(fn: () => Promise<T>, deps: DependencyList): AsyncState<T> {
  const [state, setState] = useState<{ data?: T; error?: Error; loading: boolean }>({ loading: true })
  const [tick, setTick] = useState(0)
  const fnRef = useRef(fn)
  useEffect(() => {
    fnRef.current = fn
  })

  useEffect(() => {
    let alive = true
    // Yeniden yüklemede eski veri ekranda kalır, yalnızca yükleniyor işareti açılır.
    // eslint-disable-next-line react/set-state-in-effect
    setState((s) => ({ data: s.data, loading: true }))
    fnRef.current().then(
      (data) => alive && setState({ data, loading: false }),
      (error: unknown) =>
        alive && setState({ error: error instanceof Error ? error : new Error(String(error)), loading: false }),
    )
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  return { ...state, reload }
}
