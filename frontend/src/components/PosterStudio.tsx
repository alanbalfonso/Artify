import { Download, Loader2, Sparkles } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { fetchAlbumDetail, generatePosterBlob } from '../api'
import type { AlbumItem, LibrarySource, PosterTheme } from '../types'

interface PosterStudioProps {
  albums: AlbumItem[]
  source: LibrarySource
  initialAlbumId: string | null
}

const THEMES: { id: PosterTheme; label: string; desc: string; swatch: string }[] = [
  { id: 'paper', label: 'Papel Galería', desc: 'Crema editorial', swatch: '#F4F1EA' },
  { id: 'dark', label: 'Vinilo Oscuro', desc: 'Negro mate', swatch: '#101014' },
  { id: 'tinted', label: 'Tinte del Álbum', desc: 'Color dominante', swatch: 'linear-gradient(135deg, #10b981, #3b82f6)' },
]

export function PosterStudio({ albums, source, initialAlbumId }: PosterStudioProps) {
  const [selectedAlbumId, setSelectedAlbumId] = useState<string>(
    initialAlbumId || albums[0]?.id || ''
  )
  const [theme, setTheme] = useState<PosterTheme>('paper')
  const [customTitle, setCustomTitle] = useState<string>('')
  const [customArtist, setCustomArtist] = useState<string>('')
  const [customYear, setCustomYear] = useState<string>('')
  const [tracksText, setTracksText] = useState<string>('')
  const [showPaletteHex, setShowPaletteHex] = useState<boolean>(true)

  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const lastUrlRef = useRef<string | null>(null)

  useEffect(() => {
    if (initialAlbumId) {
      setSelectedAlbumId(initialAlbumId)
    } else if (!selectedAlbumId && albums.length > 0) {
      setSelectedAlbumId(albums[0].id)
    }
  }, [initialAlbumId, albums, selectedAlbumId])

  // Populate editable fields when selected album changes
  useEffect(() => {
    const alb = albums.find((a) => a.id === selectedAlbumId)
    if (!alb) return
    setCustomTitle(alb.name)
    setCustomArtist(alb.artist)
    setCustomYear(alb.release_date ? alb.release_date.slice(0, 4) : '')
    if (alb.tracks.length > 0) {
      setTracksText(alb.tracks.map((t) => t.name).join('\n'))
    } else {
      setTracksText('')
      if (alb.source === 'spotify') {
        fetchAlbumDetail(alb.id, source)
          .then((full) => {
            if (full.tracks.length > 0) {
              setTracksText(full.tracks.map((t) => t.name).join('\n'))
            }
          })
          .catch(() => {})
      }
    }
  }, [selectedAlbumId, albums, source])

  useEffect(() => {
    if (!selectedAlbumId) return
    let cancelled = false
    setLoading(true)
    setError(null)

    const timer = setTimeout(() => {
      const parsedTracks = tracksText
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)

      generatePosterBlob({
        source,
        album_id: selectedAlbumId,
        theme,
        custom_title: customTitle.trim() || undefined,
        custom_artist: customArtist.trim() || undefined,
        custom_year: customYear.trim() || undefined,
        custom_tracks: parsedTracks.length > 0 ? parsedTracks : undefined,
        show_palette_hex: showPaletteHex,
      })
        .then((blob) => {
          if (cancelled) return
          const nextUrl = URL.createObjectURL(blob)
          if (lastUrlRef.current) URL.revokeObjectURL(lastUrlRef.current)
          lastUrlRef.current = nextUrl
          setPreviewUrl(nextUrl)
        })
        .catch((err: Error) => {
          if (!cancelled) setError(err.message)
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }, 240)

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [selectedAlbumId, source, theme, customTitle, customArtist, customYear, tracksText, showPaletteHex])

  useEffect(() => {
    return () => {
      if (lastUrlRef.current) URL.revokeObjectURL(lastUrlRef.current)
    }
  }, [])

  if (albums.length === 0) {
    return (
      <div className="rounded-3xl border border-dashed border-zinc-800 p-12 text-center text-sm text-zinc-400">
        No hay álbumes disponibles para crear un póster.
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Controls */}
      <div className="space-y-4 rounded-3xl border border-zinc-800/80 bg-zinc-900/50 p-5 lg:col-span-5">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-emerald-400" />
          <h2 className="text-base font-bold text-white">Póster Minimalista Estilo Vinilo</h2>
        </div>

        {/* Album Picker */}
        <div>
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Álbum
          </label>
          <select
            value={selectedAlbumId}
            onChange={(e) => setSelectedAlbumId(e.target.value)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2.5 text-sm text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
          >
            {albums.map((alb) => (
              <option key={alb.id} value={alb.id}>
                {alb.name} — {alb.artist}
              </option>
            ))}
          </select>
        </div>

        {/* Theme */}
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

        {/* Metadata Overrides */}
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

        {/* Tracklist */}
        <div>
          <label className="mb-1 block text-xs text-zinc-400">
            Tracklist (una canción por línea)
          </label>
          <textarea
            rows={6}
            value={tracksText}
            onChange={(e) => setTracksText(e.target.value)}
            placeholder={'01. Intro\n02. Canción principal\n03. Outro'}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 p-3 font-mono text-xs text-zinc-200 placeholder-zinc-600 focus:border-emerald-500/60 focus:outline-none"
          />
        </div>

        {previewUrl && (
          <a
            href={previewUrl}
            download={`poster-${(customTitle || 'artify').replace(/[^a-zA-Z0-9-_ ]/g, '')}.png`}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-400 px-4 py-3 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300"
          >
            <Download className="h-4 w-4" />
            <span>Descargar Póster HD (1200×1800)</span>
          </a>
        )}
      </div>

      {/* Preview */}
      <div className="flex min-h-[540px] flex-col items-center justify-center rounded-3xl border border-zinc-800/80 bg-zinc-950/80 p-6 lg:col-span-7">
        {error ? (
          <div className="rounded-2xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">
            {error}
          </div>
        ) : loading && !previewUrl ? (
          <div className="flex flex-col items-center gap-3 text-zinc-400">
            <Loader2 className="h-8 w-8 animate-spin text-emerald-400" />
            <span className="text-xs">Generando póster estilo vinilo…</span>
          </div>
        ) : previewUrl ? (
          <div className="relative flex w-full items-center justify-center">
            <img
              src={previewUrl}
              alt="Vista previa del póster"
              className={`max-h-[78vh] w-auto rounded-xl border border-zinc-800 shadow-2xl transition ${
                loading ? 'opacity-65' : 'opacity-100'
              }`}
            />
            {loading && (
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="flex items-center gap-2 rounded-full bg-black/80 px-4 py-2 text-xs text-white backdrop-blur">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-400" />
                  Actualizando…
                </span>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </div>
  )
}
