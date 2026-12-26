import { Check, Copy, Download, ExternalLink, Loader2, Music2, Sparkles, X } from 'lucide-react'
import { useState } from 'react'
import { useAlbumTracks } from '../../hooks/useAlbumTracks'
import type { AlbumItem, LibrarySource, TrackItem } from '../../types'
import { formatDurationMs } from '../../utils/format'

interface AlbumModalProps {
  album: AlbumItem
  source: LibrarySource
  onClose: () => void
  onCreateTrackCard: (album: AlbumItem, track?: TrackItem) => void
  onCreatePoster: (album: AlbumItem) => void
}

export function AlbumModal({
  album,
  source,
  onClose,
  onCreateTrackCard,
  onCreatePoster,
}: AlbumModalProps) {
  const { detail, tracks, loading: loadingTracks } = useAlbumTracks(album, source)
  const [copiedHex, setCopiedHex] = useState<string | null>(null)

  const currentAlbum = detail ?? album
  const palette = currentAlbum.colors?.palette ?? []

  const copyColor = (hex: string) => {
    navigator.clipboard?.writeText(hex)
    setCopiedHex(hex)
    setTimeout(() => setCopiedHex(null), 1400)
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-md"
      onClick={onClose}
    >
      <div
        className="relative grid max-h-[90vh] w-full max-w-3xl grid-cols-1 overflow-hidden rounded-3xl border border-zinc-800 bg-zinc-950 shadow-2xl md:grid-cols-2"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          onClick={onClose}
          className="absolute top-3.5 right-3.5 z-10 rounded-full bg-black/60 p-2 text-zinc-300 backdrop-blur hover:bg-black hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="flex flex-col justify-between bg-zinc-900/50 p-6">
          <div className="overflow-hidden rounded-2xl border border-zinc-800 shadow-2xl">
            <img
              src={currentAlbum.cover_url}
              alt={currentAlbum.name}
              className="aspect-square w-full object-cover"
            />
          </div>

          <div className="mt-4">
            <p className="mb-2 text-xs font-medium uppercase tracking-wider text-zinc-400">
              Paleta extraída (clic para copiar)
            </p>
            <div className="grid grid-cols-5 gap-2">
              {palette.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  onClick={() => copyColor(hex)}
                  className="group flex flex-col items-center gap-1 rounded-xl border border-zinc-800 bg-zinc-900 p-1.5 transition hover:border-zinc-600"
                >
                  <span
                    className="h-7 w-full rounded-lg border border-white/10"
                    style={{ backgroundColor: hex }}
                  />
                  <span className="flex items-center gap-0.5 font-mono text-[10px] text-zinc-300">
                    {copiedHex === hex ? (
                      <>
                        <Check className="h-2.5 w-2.5 text-emerald-400" />
                        <span>Copiado</span>
                      </>
                    ) : (
                      <>
                        <Copy className="h-2.5 w-2.5 opacity-0 transition group-hover:opacity-100" />
                        <span>{hex}</span>
                      </>
                    )}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-col justify-between overflow-y-auto p-6">
          <div>
            <div className="flex flex-wrap items-center gap-2 text-xs text-zinc-400">
              <span className="rounded-full border border-zinc-800 bg-zinc-900 px-2.5 py-0.5 uppercase">
                {currentAlbum.source === 'spotify' ? 'Spotify' : 'Biblioteca Local'}
              </span>
              {currentAlbum.release_date && <span>{currentAlbum.release_date.slice(0, 4)}</span>}
              {currentAlbum.total_tracks && <span>· {currentAlbum.total_tracks} canciones</span>}
            </div>

            <h2 className="mt-3 text-xl font-bold text-white">{currentAlbum.name}</h2>
            <p className="mt-1 text-sm text-zinc-300">{currentAlbum.artists.join(', ')}</p>

            <div className="mt-5">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                Tracklist
              </p>
              {loadingTracks ? (
                <div className="flex items-center gap-2 py-4 text-xs text-zinc-400">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Cargando canciones desde Spotify…</span>
                </div>
              ) : tracks.length > 0 ? (
                <ul className="max-h-56 space-y-1.5 overflow-y-auto pr-1 text-xs">
                  {tracks.map((tr) => (
                    <li
                      key={`${tr.number}-${tr.name}`}
                      className="flex items-center justify-between gap-2 rounded-lg bg-zinc-900/70 px-3 py-1.5 text-zinc-200"
                    >
                      <span className="truncate pr-1">
                        <span className="mr-2 font-mono text-zinc-500">
                          {String(tr.number).padStart(2, '0')}
                        </span>
                        {tr.name}
                      </span>
                      <div className="flex shrink-0 items-center gap-2">
                        <span className="font-mono text-zinc-500">
                          {formatDurationMs(tr.duration_ms)}
                        </span>
                        <button
                          type="button"
                          title="Crear Track Card con esta canción"
                          onClick={() => onCreateTrackCard(currentAlbum, tr)}
                          className="rounded-md border border-zinc-700/80 bg-zinc-800/80 p-1 text-zinc-300 transition hover:border-emerald-400/60 hover:text-emerald-300"
                        >
                          <Music2 className="h-3 w-3" />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="rounded-xl border border-dashed border-zinc-800 p-3 text-xs text-zinc-500">
                  En modo local las portadas no incluyen tracklist automático, pero puedes escribir
                  o editar las canciones directamente en el estudio de Póster Vinilo.
                </p>
              )}
            </div>
          </div>

          <div className="mt-6 flex flex-wrap gap-2.5 border-t border-zinc-800/80 pt-4">
            <a
              href={`${currentAlbum.cover_url}?download=1`}
              download
              className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-zinc-700 bg-zinc-900 px-4 py-2.5 text-xs font-semibold text-zinc-100 transition hover:bg-zinc-800"
            >
              <Download className="h-4 w-4" />
              <span>Descargar Portada</span>
            </a>
            <button
              type="button"
              onClick={() => onCreateTrackCard(currentAlbum)}
              className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-4 py-2.5 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/25"
            >
              <Music2 className="h-4 w-4" />
              <span>Track Card</span>
            </button>
            <button
              type="button"
              onClick={() => onCreatePoster(currentAlbum)}
              className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-emerald-400 px-4 py-2.5 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300"
            >
              <Sparkles className="h-4 w-4" />
              <span>Crear Póster Vinilo</span>
            </button>
            {currentAlbum.spotify_url && (
              <a
                href={currentAlbum.spotify_url}
                target="_blank"
                rel="noreferrer"
                title="Abrir en Spotify"
                className="flex items-center justify-center rounded-xl border border-zinc-800 bg-zinc-900 p-2.5 text-zinc-300 hover:text-white"
              >
                <ExternalLink className="h-4 w-4" />
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
