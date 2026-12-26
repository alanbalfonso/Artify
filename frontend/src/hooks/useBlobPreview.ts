import { useEffect, useRef, useState } from 'react'
import { isAbortError } from '../api'

export interface BlobPreviewResult {
  previewUrl: string | null
  loading: boolean
  error: string | null
}

export function useBlobPreview<TParams>(
  params: TParams,
  enabled: boolean,
  fetcher: (params: TParams, signal: AbortSignal) => Promise<Blob>,
  debounceMs = 240
): BlobPreviewResult {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const lastUrlRef = useRef<string | null>(null)
  const fetcherRef = useRef(fetcher)

  useEffect(() => {
    fetcherRef.current = fetcher
  }, [fetcher])

  const serializedKey = enabled ? JSON.stringify(params) : ''

  useEffect(() => {
    if (!enabled || !serializedKey) return
    const controller = new AbortController()
    const parsedParams = JSON.parse(serializedKey) as TParams

    const timer = setTimeout(() => {
      setLoading(true)
      setError(null)
      fetcherRef
        .current(parsedParams, controller.signal)
        .then((blob) => {
          if (controller.signal.aborted) return
          const nextUrl = URL.createObjectURL(blob)
          if (lastUrlRef.current) URL.revokeObjectURL(lastUrlRef.current)
          lastUrlRef.current = nextUrl
          setPreviewUrl(nextUrl)
        })
        .catch((err: unknown) => {
          if (controller.signal.aborted || isAbortError(err)) return
          setError(err instanceof Error ? err.message : 'Error generando la vista previa')
        })
        .finally(() => {
          if (!controller.signal.aborted) {
            setLoading(false)
          }
        })
    }, debounceMs)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [enabled, serializedKey, debounceMs])

  useEffect(() => {
    return () => {
      if (lastUrlRef.current) {
        URL.revokeObjectURL(lastUrlRef.current)
        lastUrlRef.current = null
      }
    }
  }, [])

  return { previewUrl, loading, error }
}
