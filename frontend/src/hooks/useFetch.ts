import { useCallback, useEffect, useState, type DependencyList } from 'react'

interface FetchState<T> {
  data: T | null
  error: string | null
  loading: boolean
}

/**
 * Runs `load` when `deps` change and keeps the result.
 * Previous data stays visible while reloading, so polling does not flicker.
 */
export function useFetch<T>(load: () => Promise<T>, deps: DependencyList) {
  const [state, setState] = useState<FetchState<T>>({ data: null, error: null, loading: true })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let active = true
    setState((s) => ({ ...s, loading: true }))
    load().then(
      (data) => {
        if (active) setState({ data, error: null, loading: false })
      },
      (err: unknown) => {
        const message = err instanceof Error ? err.message : 'Nepoznata greška.'
        if (active) setState((s) => ({ ...s, error: message, loading: false }))
      },
    )
    return () => {
      active = false
    }
    // `load` is recreated on every render; `deps` say when it really changes.
  }, [...deps, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  const setData = useCallback((data: T) => setState((s) => ({ ...s, data })), [])

  return { ...state, reload, setData }
}
