import { Check, Music2, Sparkles } from 'lucide-react'
import type { AlbumItem } from '../../types'

interface AlbumCardProps {
  album: AlbumItem
  selected: boolean
  selectionMode: boolean
  onToggleSelect: (id: string) => void
  onOpenDetail: (album: AlbumItem) => void
  onOpenTrackCard: (album: AlbumItem) => void
  onOpenPoster: (album: AlbumItem) => void
}

export function AlbumCard({
  album,
  selected,
  selectionMode,
  onToggleSelect,
  onOpenDetail,
  onOpenTrackCard,
  onOpenPoster,
}: AlbumCardProps) {
  const dominant = album.colors?.dominant_hex ?? '#27272a'
  const palette = album.colors?.palette ?? []

  return (
    <div
      className={`group relative flex flex-col overflow-hidden rounded-2xl border bg-zinc-900/60 transition duration-200 hover:-translate-y-0.5 ${
        selected
          ? 'border-emerald-400 ring-2 ring-emerald-400/30'
          : 'border-zinc-800/80 hover:border-zinc-700'
      }`}
    >
      <div
        className="pointer-events-none absolute -top-12 left-1/2 h-28 w-4/5 -translate-x-1/2 rounded-full opacity-25 blur-2xl transition group-hover:opacity-45"
        style={{ backgroundColor: dominant }}
      />

      <div className="relative aspect-square w-full overflow-hidden bg-zinc-950">
        <button
          type="button"
          onClick={() => onOpenDetail(album)}
          className="block h-full w-full text-left focus:outline-none"
        >
          <img
            src={album.cover_url}
            alt={`${album.name} - ${album.artist}`}
            loading="lazy"
            className="h-full w-full object-cover transition duration-300 group-hover:scale-[1.03]"
          />
        </button>

        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation()
            onToggleSelect(album.id)
          }}
          title={selected ? 'Quitar de selección' : 'Seleccionar portada'}
          className={`absolute top-2.5 left-2.5 flex h-7 w-7 items-center justify-center rounded-lg border backdrop-blur-md transition ${
            selected
              ? 'border-emerald-300 bg-emerald-500 text-zinc-950 opacity-100'
              : selectionMode
                ? 'border-white/30 bg-black/60 text-white/80 opacity-100 hover:border-emerald-300 hover:text-white'
                : 'border-white/20 bg-black/50 text-white opacity-0 group-hover:opacity-100'
          }`}
        >
          <Check className="h-4 w-4 stroke-[2.5]" />
        </button>

        <div className="absolute top-2.5 right-2.5 flex items-center gap-1.5 opacity-0 transition group-hover:opacity-100">
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation()
              onOpenTrackCard(album)
            }}
            title="Crear Track / Lyric Card"
            className="flex items-center gap-1 rounded-lg border border-white/15 bg-black/60 px-2 py-1 text-[11px] font-medium text-white backdrop-blur-md transition hover:bg-black/80"
          >
            <Music2 className="h-3 w-3 text-emerald-300" />
            <span>Tarjeta</span>
          </button>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation()
              onOpenPoster(album)
            }}
            title="Crear Póster estilo vinilo"
            className="flex items-center gap-1 rounded-lg border border-white/15 bg-black/60 px-2 py-1 text-[11px] font-medium text-white backdrop-blur-md transition hover:bg-black/80"
          >
            <Sparkles className="h-3 w-3 text-emerald-300" />
            <span>Póster</span>
          </button>
        </div>
      </div>

      <div className="relative flex flex-1 flex-col justify-between gap-2.5 p-3.5">
        <div>
          <button
            type="button"
            onClick={() => onOpenDetail(album)}
            className="line-clamp-1 text-left text-sm font-semibold text-zinc-100 hover:text-emerald-300"
            title={album.name}
          >
            {album.name}
          </button>
          <p className="mt-0.5 line-clamp-1 text-xs text-zinc-400" title={album.artist}>
            {album.artist}
          </p>
        </div>

        {palette.length > 0 && (
          <div className="flex items-center gap-1.5 pt-0.5">
            {palette.slice(0, 5).map((hex) => (
              <span
                key={hex}
                title={hex}
                className="h-3 w-full rounded-sm border border-white/10"
                style={{ backgroundColor: hex }}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
