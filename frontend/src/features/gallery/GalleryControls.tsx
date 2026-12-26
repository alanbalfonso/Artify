import { ArrowUpDown, CheckSquare, Palette, Search, Square, X } from 'lucide-react'
import type { SortMode } from '../../types'

interface GalleryControlsProps {
  visibleCount: number
  totalCount: number
  artists: string[]
  search: string
  onSearchChange: (v: string) => void
  selectedArtist: string
  onArtistChange: (v: string) => void
  colorFamily: string
  onColorFamilyChange: (v: string) => void
  sortMode: SortMode
  onSortModeChange: (v: SortMode) => void
  allVisibleSelected: boolean
  onSelectAllVisible: () => void
}

const COLOR_FILTERS: { id: string; label: string; dot: string }[] = [
  { id: 'all', label: 'Todos', dot: 'linear-gradient(135deg, #f43f5e, #f59e0b, #10b981, #3b82f6, #a855f7)' },
  { id: 'red', label: 'Rojo', dot: '#ef4444' },
  { id: 'orange', label: 'Naranja', dot: '#f97316' },
  { id: 'yellow', label: 'Amarillo', dot: '#eab308' },
  { id: 'green', label: 'Verde', dot: '#22c55e' },
  { id: 'cyan', label: 'Cian', dot: '#06b6d4' },
  { id: 'blue', label: 'Azul', dot: '#3b82f6' },
  { id: 'purple', label: 'Morado', dot: '#a855f7' },
  { id: 'pink', label: 'Rosa', dot: '#ec4899' },
  { id: 'neutral', label: 'Neutro', dot: '#71717a' },
]

export function GalleryControls({
  visibleCount,
  totalCount,
  artists,
  search,
  onSearchChange,
  selectedArtist,
  onArtistChange,
  colorFamily,
  onColorFamilyChange,
  sortMode,
  onSortModeChange,
  allVisibleSelected,
  onSelectAllVisible,
}: GalleryControlsProps) {
  return (
    <div className="rounded-2xl border border-zinc-800/80 bg-zinc-900/40 p-4 backdrop-blur">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
        <div className="relative md:col-span-5">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-zinc-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Buscar álbum o artista…"
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 py-2.5 pr-9 pl-10 text-sm text-zinc-100 placeholder-zinc-500 focus:border-emerald-500/60 focus:outline-none"
          />
          {search && (
            <button
              type="button"
              onClick={() => onSearchChange('')}
              className="absolute top-1/2 right-3 -translate-y-1/2 text-zinc-500 hover:text-zinc-200"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <div className="md:col-span-4">
          <select
            value={selectedArtist}
            onChange={(e) => onArtistChange(e.target.value)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3.5 py-2.5 text-sm text-zinc-200 focus:border-emerald-500/60 focus:outline-none"
          >
            <option value="">Todos los artistas ({artists.length})</option>
            {artists.map((ar) => (
              <option key={ar} value={ar}>
                {ar}
              </option>
            ))}
          </select>
        </div>

        <div className="relative md:col-span-3">
          <ArrowUpDown className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-zinc-500" />
          <select
            value={sortMode}
            onChange={(e) => onSortModeChange(e.target.value as SortMode)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 py-2.5 pr-3.5 pl-10 text-sm text-zinc-200 focus:border-emerald-500/60 focus:outline-none"
          >
            <option value="default">Orden: Recientes</option>
            <option value="color">Arcoíris por color</option>
            <option value="brightness">Luminosidad</option>
            <option value="title">Título (A-Z)</option>
            <option value="artist">Artista (A-Z)</option>
          </select>
        </div>
      </div>

      <div className="mt-3.5 flex flex-wrap items-center justify-between gap-3 border-t border-zinc-800/70 pt-3.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 flex items-center gap-1 text-xs font-medium text-zinc-400">
            <Palette className="h-3.5 w-3.5" />
            <span>Color:</span>
          </span>
          {COLOR_FILTERS.map((cf) => {
            const active = colorFamily === cf.id
            return (
              <button
                key={cf.id}
                type="button"
                onClick={() => onColorFamilyChange(cf.id)}
                className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition ${
                  active
                    ? 'border-emerald-400/60 bg-emerald-500/15 text-emerald-200'
                    : 'border-zinc-800 bg-zinc-950/70 text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                }`}
              >
                <span
                  className="h-2.5 w-2.5 rounded-full border border-white/20"
                  style={{ background: cf.dot }}
                />
                <span>{cf.label}</span>
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-3">
          {visibleCount > 0 && (
            <button
              type="button"
              onClick={onSelectAllVisible}
              className="flex items-center gap-1.5 rounded-full border border-zinc-800 bg-zinc-950/80 px-3 py-1 text-xs font-medium text-zinc-300 transition hover:border-zinc-700 hover:text-white"
            >
              {allVisibleSelected ? (
                <CheckSquare className="h-3.5 w-3.5 text-emerald-400" />
              ) : (
                <Square className="h-3.5 w-3.5 text-zinc-500" />
              )}
              <span>{allVisibleSelected ? 'Deseleccionar visibles' : 'Seleccionar todos'}</span>
            </button>
          )}
          <span className="text-xs text-zinc-400">
            Mostrando <strong className="text-zinc-200">{visibleCount}</strong> de{' '}
            <strong className="text-zinc-200">{totalCount}</strong> álbumes
          </span>
        </div>
      </div>
    </div>
  )
}
