import type { AlbumItem, AlbumsResponse, LibrarySource, SortMode } from '../types'
import { requestBlob, requestJson } from './client'

export interface FetchAlbumsParams {
  source: LibrarySource
  search?: string
  artist?: string
  colorFamily?: string
  sort?: SortMode
  refresh?: boolean
  signal?: AbortSignal
}

export async function fetchAlbums(params: FetchAlbumsParams): Promise<AlbumsResponse> {
  const qs = new URLSearchParams()
  qs.set('source', params.source)
  if (params.search) qs.set('search', params.search)
  if (params.artist) qs.set('artist', params.artist)
  if (params.colorFamily && params.colorFamily !== 'all') qs.set('color_family', params.colorFamily)
  if (params.sort) qs.set('sort', params.sort)
  if (params.refresh) qs.set('refresh', 'true')

  return requestJson<AlbumsResponse>(`/api/albums?${qs.toString()}`, {
    signal: params.signal,
  })
}

export async function fetchAlbumDetail(
  albumId: string,
  source: LibrarySource,
  signal?: AbortSignal
): Promise<AlbumItem> {
  return requestJson<AlbumItem>(
    `/api/albums/${encodeURIComponent(albumId)}?source=${source}`,
    { signal }
  )
}

export async function downloadAlbumsZip(
  payload: {
    source: LibrarySource
    album_ids: string[]
  },
  signal?: AbortSignal
): Promise<Blob> {
  return requestBlob('/api/albums/download-zip', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
}
