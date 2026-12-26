import { Download, Sparkles } from 'lucide-react'
import { useCallback, useMemo, useRef, useState } from 'react'
import { generatePosterBlob } from '../../api'
import { StudioPreviewPane } from '../../components/StudioPreviewPane'
import { useAlbumTracks } from '../../hooks/useAlbumTracks'
import { useBlobPreview } from '../../hooks/useBlobPreview'
import type { AlbumItem, LibrarySource, PosterTheme } from '../../types'
import { sanitizeDownloadFilename } from '../../utils/format'

interface PosterStudioProps {
  albums: AlbumItem[]
  source: LibrarySource
  initialAlbumId: string | null
}

const THEMES: { id: PosterTheme; label: string; desc: string; swatch: string }[] = [
  { id: 'paper', label: 'Papel Galería', desc: 'Crema editorial', swatch: '#F4F1EA' },
  { id: 'dark', label: 'Vinilo Oscuro', desc: 'Negro mate', swatch: '#101014' },
  {
    id: 'tinted',
    label: 'Tinte del Álbum',
    desc: 'Color dominante',
    swatch: 'linear-gradient(135deg, #10b981, #3b82f6)',
  },
]

export function PosterStudio({ albums, source, initialAlbumId }: PosterStudioProps) {
  const initialAlbum = useMemo(() => {
    if (initialAlbumId) {
      const found = albums.find((a) => a.id === initialAlbumId)
      if (found) return found
    }
    return albums[0] ?? null
  }, [albums, initialAlbumId])

  const [selectedAlbumId, setSelectedAlbumId] = useState<string>(initialAlbum?.id ?? '')
  const [theme, setTheme] = useState<PosterTheme>('paper')
  const [customTitle, setCustomTitle] = useState<string>(initialAlbum?.name ?? '')
  const [customArtist, setCustomArtist] = useState<string>(initialAlbum?.artist ?? '')
  const [customYear, setCustomYear] = useState<string>(
    initialAlbum?.release_date ? initialAlbum.release_date.slice(0, 4) : ''
  )
  const [tracksText, setTracksText] = useState<string>(
    initialAlbum && initialAlbum.tracks.length > 0
      ? initialAlbum.tracks.map((t) => t.name).join('\n')
      : ''
  )
  const [showPaletteHex, setShowPaletteHex] = useState<boolean>(true)
  const userEditedTracksRef = useRef<boolean>(false)

  const effectiveAlbumId = selectedAlbumId || albums[0]?.id || ''
  const activeAlbum = useMemo(
    () => albums.find((a) => a.id === effectiveAlbumId) ?? null,
    [albums, effectiveAlbumId]
  )

  const handleHydratedTracks = useCallback((full: AlbumItem) => {
    if (!userEditedTracksRef.current && full.tracks.length > 0) {
      setTracksText(full.tracks.map((t) => t.name).join('\n'))
    }
  }, [])

  useAlbumTracks(activeAlbum, source, handleHydratedTracks)

  const handleAlbumChange = (nextAlbumId: string) => {
    setSelectedAlbumId(nextAlbumId)
    userEditedTracksRef.current = false
    const alb = albums.find((a) => a.id === nextAlbumId)
    if (!alb) return
    setCustomTitle(alb.name)
    setCustomArtist(alb.artist)
    setCustomYear(alb.release_date ? alb.release_date.slice(0, 4) : '')
    setTracksText(alb.tracks.length > 0 ? alb.tracks.map((t) => t.name).join('\n') : '')
  }

  const parsedTracks = useMemo(
    () =>
      tracksText
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean),
    [tracksText]
  )

  const previewParams = useMemo(
    () => ({
      source,
      album_id: effectiveAlbumId,
      theme,
      custom_title: customTitle.trim() || undefined,
      custom_artist: customArtist.trim() || undefined,
      custom_year: customYear.trim() || undefined,
      custom_tracks: parsedTracks.length > 0 ? parsedTracks : undefined,
      show_palette_hex: showPaletteHex,
    }),
    [source, effectiveAlbumId, theme, customTitle, customArtist, customYear, parsedTracks, showPaletteHex]
  )

  const { previewUrl, loading, error } = useBlobPreview(
    previewParams,
    Boolean(effectiveAlbumId),
    generatePosterBlob,
    240
  )

  if (albums.length === 0) {
    return (
      <div className="rounded-3xl border border-dashed border-zinc-800 p-12 text-center text-sm text-zinc-400">
        No hay álbumes disponibles para crear un póster.
      </div>
    )
  }

  const downloadFilename = `poster-${sanitizeDownloadFilename(customTitle || activeAlbum?.name || 'artify')}.png`

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="space-y-4 rounded-3xl border border-zinc-800/80 bg-zinc-900/50 p-5 lg:col-span-5">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-emerald-400" />
          <h2 className="text-base font-bold text-white">Póster Minimalista Estilo Vinilo</h2>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Álbum
          </label>
          <select
            value={effectiveAlbumId}
            onChange={(e) => handleAlbumChange(e.target.value)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2.5 text-sm text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
          >
            {albums.map((alb) => (
              <option key={alb.id} value={alb.id}>
                {alb.name} — {alb.artist}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Estilo del póster
          </label>
          <div className="grid grid-cols-3 gap-2">
            {THEMES.map((t) => {
              const active = theme === t.id
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTheme(t.id)}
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
            <label className="mb-1 block text-xs text-zinc-400">Título</label>
            <input
              type="text"
              value={customTitle}
              onChange={(e) => setCustomTitle(e.target.value)}
              className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-zinc-400">Artista</label>
            <input
              type="text"
              value={customArtist}
              onChange={(e) => setCustomArtist(e.target.value)}
              className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 items-end gap-3">
          <div>
            <label className="mb-1 block text-xs text-zinc-400">Año (opcional)</label>
            <input
              type="text"
              placeholder="Ej. 2024"
              value={customYear}
              onChange={(e) => setCustomYear(e.target.value)}
              className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
            />
          </div>
          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-300">
            <span>Códigos HEX</span>
            <input
              type="checkbox"
              checked={showPaletteHex}
              onChange={(e) => setShowPaletteHex(e.target.checked)}
              className="h-4 w-4 accent-emerald-400"
            />
          </label>
        </div>

        <div>
          <label className="mb-1 block text-xs text-zinc-400">
            Tracklist (una canción por línea)
          </label>
          <textarea
            rows={6}
            value={tracksText}
            onChange={(e) => {
              userEditedTracksRef.current = true
              setTracksText(e.target.value)
            }}
            placeholder={'01. Intro\n02. Canción principal\n03. Outro'}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 p-3 font-mono text-xs text-zinc-200 placeholder-zinc-600 focus:border-emerald-500/60 focus:outline-none"
          />
        </div>

        {previewUrl && (
          <a
            href={previewUrl}
            download={downloadFilename}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-400 px-4 py-3 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300"
          >
            <Download className="h-4 w-4" />
            <span>Descargar Póster HD (1200×1800)</span>
          </a>
        )}
      </div>

      <StudioPreviewPane
        previewUrl={previewUrl}
        loading={loading}
        error={error}
        alt="Vista previa del póster"
        loadingLabel="Generando póster estilo vinilo…"
        imageClassName="max-h-[78vh] w-auto rounded-xl border border-zinc-800 shadow-2xl transition"
      />
    </div>
  )
}
