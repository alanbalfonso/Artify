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

export interface SyncResult {
  downloaded: number
  updated: number
  skipped: number
  removed: number
  total_spotify_albums: number
}

export type ActiveTab = 'gallery' | 'collage' | 'poster'
export type LibrarySource = 'auto' | 'local' | 'spotify'
export type SortMode = 'default' | 'title' | 'artist' | 'color' | 'brightness'

export type CollagePreset =
  | 'grid_3x3'
  | 'grid_4x4'
  | 'grid_5x5'
  | 'wallpaper_16_9'
  | 'wallpaper_9_16'

export type CollageOrder = 'default' | 'color' | 'brightness' | 'random'
export type PosterTheme = 'paper' | 'dark' | 'tinted'
