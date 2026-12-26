const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

function resolveUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path
  return `${API_BASE}${path.startsWith('/') ? path : `/${path}`}`
}

export async function parseApiError(res: Response): Promise<string> {
  try {
    const data = await res.json()
    if (typeof data?.detail === 'string') return data.detail
    if (Array.isArray(data?.detail)) {
      const messages = data.detail
        .map((item: { msg?: unknown }) => (typeof item?.msg === 'string' ? item.msg : ''))
        .filter(Boolean)
      if (messages.length > 0) return messages.join(' · ')
    }
  } catch {
    // Ignore invalid JSON response bodies
  }
  return `Error HTTP ${res.status}`
}

export async function requestJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(resolveUrl(path), {
    credentials: 'include',
    ...init,
  })
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.json() as Promise<T>
}

export async function requestBlob(path: string, init: RequestInit = {}): Promise<Blob> {
  const res = await fetch(resolveUrl(path), {
    credentials: 'include',
    ...init,
  })
  if (!res.ok) throw new Error(await parseApiError(res))
  return res.blob()
}

export function isAbortError(err: unknown): boolean {
  return err instanceof DOMException
    ? err.name === 'AbortError'
    : err instanceof Error && err.name === 'AbortError'
}
