import type {
  AlbumItem,
  AlbumsResponse,
  AuthStatus,
  CollageOrder,
  CollagePreset,
  LibrarySource,
  PosterTheme,
  SortMode,
  SyncResult,
} from './types'

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json()
    if (typeof data?.detail === 'string') return data.detail
  } catch {
    // ignore JSON error
  }
  return `Error HTTP ${res.status}`
}

export async function fetchAuthStatus(): Promise<AuthStatus> {
  const res = await fetch('/api/auth/status', { credentials: 'include' })
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function logoutSpotify(): Promise<void> {
  const res = await fetch('/api/auth/logout', {
    method: 'POST',
    credentials: 'include',
  })
  if (!res.ok) throw new Error(await parseError(res))
}

export async function fetchAlbums(params: {
  source: LibrarySource
  search?: string
  artist?: string
  colorFamily?: string
  sort?: SortMode
  refresh?: boolean
}): Promise<AlbumsResponse> {
  const qs = new URLSearchParams()
  qs.set('source', params.source)
  if (params.search) qs.set('search', params.search)
  if (params.artist) qs.set('artist', params.artist)
  if (params.colorFamily && params.colorFamily !== 'all') qs.set('color_family', params.colorFamily)
  if (params.sort) qs.set('sort', params.sort)
  if (params.refresh) qs.set('refresh', 'true')

  const res = await fetch(`/api/albums?${qs.toString()}`, { credentials: 'include' })
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function fetchAlbumDetail(albumId: string, source: LibrarySource): Promise<AlbumItem> {
  const res = await fetch(`/api/albums/${encodeURIComponent(albumId)}?source=${source}`, {
    credentials: 'include',
  })
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function syncSpotifyLibrary(pruneRemoved = false): Promise<SyncResult> {
  const res = await fetch('/api/albums/sync', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prune_removed: pruneRemoved }),
  })
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function generateCollageBlob(payload: {
  source: LibrarySource
  preset: CollagePreset
  order: CollageOrder
  gap: number
  background_color: string
  show_labels: boolean
  album_ids?: string[]
}): Promise<Blob> {
  const res = await fetch('/api/studio/collage', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(await parseError(res))
  return res.blob()
}

export async function generatePosterBlob(payload: {
  source: LibrarySource
  album_id: string
  theme: PosterTheme
  custom_title?: string
  custom_artist?: string
  custom_year?: string
  custom_tracks?: string[]
  show_palette_hex: boolean
}): Promise<Blob> {
  const res = await fetch('/api/studio/poster', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(await parseError(res))
  return res.blob()
}
