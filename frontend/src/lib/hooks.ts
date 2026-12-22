import { useCallback, useEffect, useState } from 'react'
import { useBeforeUnload, useBlocker } from 'react-router-dom'
import { api, messageOf } from './api'

export function useResource<T>(path: string, version = 0, keep = false) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<{ key: string; data?: T; error?: string }>({ key: '' })
  const key = `${path}:${version}:${attempt}`
  useEffect(() => {
    const controller = new AbortController()
    api<T>(path, 'GET', undefined, controller.signal).then(
      data => { if (!controller.signal.aborted) setResult({ key, data }) },
      error => { if (!controller.signal.aborted) setResult({ key, error: messageOf(error) }) },
    )
    return () => controller.abort()
  }, [path, key])
  const retry = useCallback(() => setAttempt(n => n + 1), [])
  return { ...(result.key === key || (keep && result.key.startsWith(`${path}:`) && result.data !== undefined) ? result : { data: undefined, error: undefined }), retry }
}

export function useUnsaved(dirty: boolean, bypass: React.RefObject<boolean>) {
  const blocker = useBlocker(({ currentLocation, nextLocation }) => dirty && !bypass.current && currentLocation.key !== nextLocation.key)
  useBeforeUnload(useCallback(event => {
    if (dirty && !bypass.current) { event.preventDefault(); event.returnValue = '' }
  }, [dirty, bypass]))
  return blocker
}
