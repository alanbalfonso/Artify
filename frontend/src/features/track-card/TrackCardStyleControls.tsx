import { Smartphone, Square } from 'lucide-react'
import type { AlbumItem, TrackCardFormat, TrackCardTheme, TrackItem } from '../../types'
import { formatDurationMs } from '../../utils/format'

const FORMATS: { id: TrackCardFormat; label: string; dims: string; icon: typeof Square }[] = [
  { id: 'square', label: 'Post 1:1', dims: '1080×1080', icon: Square },
  { id: 'story', label: 'Story 9:16', dims: '1080×1920', icon: Smartphone },
]

const THEMES: { id: TrackCardTheme; label: string; desc: string; swatch: string }[] = [
  {
    id: 'glass',
    label: 'Glass',
    desc: 'Cristal difuminado',
    swatch: 'linear-gradient(135deg, rgba(255,255,255,0.28), rgba(16,185,129,0.22), #12121a)',
  },
  {
    id: 'gradient',
    label: 'Degradado',
    desc: 'Paleta cromática',
    swatch: 'linear-gradient(135deg, #3b82f6, #10b981, #f59e0b)',
  },
  {
    id: 'minimal',
    label: 'Minimal',
    desc: 'Hi-Fi oscuro',
    swatch: 'radial-gradient(circle at 50% 45%, #27272a, #0b0b10)',
  },
]

interface TrackCardStyleControlsProps {
  albums: AlbumItem[]
  effectiveAlbumId: string
  onAlbumChange: (albumId: string) => void
  availableTracks: TrackItem[]
  selectedTrackKey: string
  onTrackSelect: (trackKey: string) => void
  format: TrackCardFormat
  onFormatChange: (fmt: TrackCardFormat) => void
  theme: TrackCardTheme
  onThemeChange: (theme: TrackCardTheme) => void
  trackName: string
  onTrackNameChange: (value: string) => void
  artistName: string
  onArtistNameChange: (value: string) => void
}

export function TrackCardStyleControls({
  albums,
  effectiveAlbumId,
  onAlbumChange,
  availableTracks,
  selectedTrackKey,
  onTrackSelect,
  format,
  onFormatChange,
  theme,
  onThemeChange,
  trackName,
  onTrackNameChange,
  artistName,
  onArtistNameChange,
}: TrackCardStyleControlsProps) {
  return (
    <>
      <div>
        <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
          Álbum
        </label>
        <select
          value={effectiveAlbumId}
          onChange={(e) => onAlbumChange(e.target.value)}
          className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2.5 text-sm text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
        >
          {albums.map((alb) => (
            <option key={alb.id} value={alb.id}>
              {alb.name} — {alb.artist}
            </option>
          ))}
        </select>
      </div>

      {availableTracks.length > 0 && (
        <div>
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Canción del álbum
          </label>
          <select
            value={selectedTrackKey}
            onChange={(e) => onTrackSelect(e.target.value)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2.5 text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
          >
            {availableTracks.map((tr) => (
              <option key={`${tr.number}-${tr.name}`} value={String(tr.number)}>
                {String(tr.number).padStart(2, '0')}. {tr.name}
                {tr.duration_ms ? ` (${formatDurationMs(tr.duration_ms, '3:30')})` : ''}
              </option>
            ))}
            <option value="custom">Personalizada / escribir manualmente</option>
          </select>
        </div>
      )}

      <div>
        <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
          Formato
        </label>
        <div className="grid grid-cols-2 gap-2">
          {FORMATS.map((f) => {
            const Icon = f.icon
            const active = format === f.id
            return (
              <button
                key={f.id}
                type="button"
                onClick={() => onFormatChange(f.id)}
                className={`flex items-center gap-2.5 rounded-xl border px-3 py-2.5 text-left transition ${
                  active
                    ? 'border-emerald-400 bg-emerald-500/15 text-white'
                    : 'border-zinc-800 bg-zinc-950/70 text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <div>
                  <div className="text-xs font-semibold">{f.label}</div>
                  <div className="text-[10px] text-zinc-500">{f.dims}</div>
                </div>
              </button>
            )
          })}
        </div>
      </div>

      <div>
        <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
          Estilo visual
        </label>
        <div className="grid grid-cols-3 gap-2">
          {THEMES.map((t) => {
            const active = theme === t.id
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => onThemeChange(t.id)}
                className={`flex flex-col items-start gap-1.5 rounded-xl border p-2.5 text-left transition ${
                  active
                    ? 'border-emerald-400 bg-emerald-500/15 text-white'
                    : 'border-zinc-800 bg-zinc-950/70 text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                }`}
              >
                <span
                  className="h-4 w-full rounded border border-white/15"
                  style={{ background: t.swatch }}
                />
                <span className="text-xs font-semibold">{t.label}</span>
                <span className="text-[10px] text-zinc-500">{t.desc}</span>
              </button>
            )
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs text-zinc-400">Título de canción</label>
          <input
            type="text"
            value={trackName}
            onChange={(e) => onTrackNameChange(e.target.value)}
            placeholder="Ej. Noche de vinilo"
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-zinc-400">Artista</label>
          <input
            type="text"
            value={artistName}
            onChange={(e) => onArtistNameChange(e.target.value)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
          />
        </div>
      </div>
    </>
  )
}
