export type ColorFamily =
  | 'red'
  | 'orange'
  | 'yellow'
  | 'green'
  | 'cyan'
  | 'blue'
  | 'purple'
  | 'pink'
  | 'neutral'

export interface ColorInfo {
  dominant_hex: string
  palette: string[]
  hue: number
  saturation: number
  luminance: number
  color_family: ColorFamily
}

export interface TrackItem {
  number: number
  name: string
  duration_ms?: number | null
  artists: string[]
}

export interface AlbumItem {
  id: string
  name: string
  artist: string
  artists: string[]
  release_date?: string | null
  total_tracks?: number | null
  cover_url: string
  remote_cover_url?: string | null
  local_filename?: string | null
  source: 'local' | 'spotify'
  spotify_url?: string | null
  colors?: ColorInfo | null
  tracks: TrackItem[]
}

export interface UserProfile {
  id: string
  display_name: string
  avatar_url?: string | null
}

export interface AuthStatus {
  authenticated: boolean
  spotify_configured: boolean
  redirect_uri: string
  user?: UserProfile | null
  local_album_count: number
}

export interface AlbumsResponse {
  source: 'local' | 'spotify'
  total: number
  count: number
  artists: string[]
  items: AlbumItem[]
}

export type ActiveTab = 'gallery' | 'track-card' | 'poster'
export type LibrarySource = 'auto' | 'local' | 'spotify'
export type SortMode = 'default' | 'title' | 'artist' | 'color' | 'brightness'

export type PosterTheme = 'paper' | 'dark' | 'tinted'
export type TrackCardFormat = 'square' | 'story'
export type TrackCardTheme = 'glass' | 'gradient' | 'minimal'

export interface LyricLine {
  index: number
  text: string
  timestamp_ms?: number | null
  timestamp_label?: string | null
}

export interface LyricsLookupResponse {
  found: boolean
  instrumental: boolean
  synced: boolean
  track_name: string
  artist_name: string
  album_name?: string | null
  duration_seconds?: number | null
  source: string
  lines: LyricLine[]
}
