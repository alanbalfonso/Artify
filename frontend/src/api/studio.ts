import type {
  LibrarySource,
  LyricsLookupResponse,
  PosterTheme,
  TrackCardFormat,
  TrackCardTheme,
} from '../types'
import { requestBlob, requestJson } from './client'

export interface PosterPayload {
  source: LibrarySource
  album_id: string
  theme: PosterTheme
  custom_title?: string
  custom_artist?: string
  custom_year?: string
  custom_tracks?: string[]
  show_palette_hex: boolean
}

export interface TrackCardPayload {
  source: LibrarySource
  album_id: string
  format: TrackCardFormat
  theme: TrackCardTheme
  track_name?: string
  artist_name?: string
  album_name?: string
  lyrics?: string
  timestamp_current?: string
  duration_label?: string
  show_waveform: boolean
  show_palette: boolean
}

export interface TrackLyricsParams {
  track_name: string
  artist_name: string
  album_name?: string
  duration_seconds?: number
  signal?: AbortSignal
}

export async function generatePosterBlob(
  payload: PosterPayload,
  signal?: AbortSignal
): Promise<Blob> {
  return requestBlob('/api/studio/poster', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
}

export async function generateTrackCardBlob(
  payload: TrackCardPayload,
  signal?: AbortSignal
): Promise<Blob> {
  return requestBlob('/api/studio/track-card', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
}

export async function fetchTrackLyrics(params: TrackLyricsParams): Promise<LyricsLookupResponse> {
  const qs = new URLSearchParams()
  qs.set('track_name', params.track_name)
  qs.set('artist_name', params.artist_name)
  if (params.album_name) qs.set('album_name', params.album_name)
  if (params.duration_seconds && params.duration_seconds > 0) {
    qs.set('duration_seconds', String(Math.round(params.duration_seconds)))
  }

  return requestJson<LyricsLookupResponse>(`/api/studio/lyrics?${qs.toString()}`, {
    signal: params.signal,
  })
}
