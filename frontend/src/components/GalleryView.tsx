import { ArrowUpDown, Disc3, Grid, Palette, Search, X } from 'lucide-react'
import type { AlbumItem, SortMode } from '../types'
import { AlbumCard } from './AlbumCard'

interface GalleryViewProps {
  albums: AlbumItem[]
  totalCount: number
  artists: string[]
  loading: boolean
  search: string
  onSearchChange: (v: string) => void
  selectedArtist: string
  onArtistChange: (v: string) => void
  colorFamily: string
  onColorFamilyChange: (v: string) => void
  sortMode: SortMode
  onSortModeChange: (v: SortMode) => void
  selectedIds: string[]
  onToggleSelect: (id: string) => void
  onClearSelection: () => void
  onGoToCollageWithSelected: () => void
  onOpenDetail: (album: AlbumItem) => void
  onOpenPoster: (album: AlbumItem) => void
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

export function GalleryView({
  albums,
  totalCount,
  artists,
  loading,
  search,
  onSearchChange,
  selectedArtist,
  onArtistChange,
  colorFamily,
  onColorFamilyChange,
  sortMode,
  onSortModeChange,
  selectedIds,
  onToggleSelect,
  onClearSelection,
  onGoToCollageWithSelected,
  onOpenDetail,
  onOpenPoster,
}: GalleryViewProps) {
  return (
    <div className="space-y-6">
      {/* Controls Bar */}
      <div className="rounded-2xl border border-zinc-800/80 bg-zinc-900/40 p-4 backdrop-blur">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          {/* Search */}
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

          {/* Artist Filter */}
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

          {/* Sort Mode */}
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

        {/* Color Family Chips */}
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

          <span className="text-xs text-zinc-400">
            Mostrando <strong className="text-zinc-200">{albums.length}</strong> de{' '}
            <strong className="text-zinc-200">{totalCount}</strong> álbumes
          </span>
        </div>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
          {Array.from({ length: 10 }).map((_, idx) => (
            <div
              key={idx}
              className="aspect-square animate-pulse rounded-2xl border border-zinc-800 bg-zinc-900/60"
            />
          ))}
        </div>
      ) : albums.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-zinc-800 bg-zinc-900/20 px-6 py-16 text-center">
          <Disc3 className="mb-3 h-10 w-10 text-zinc-600" />
          <h3 className="text-base font-semibold text-zinc-200">No se encontraron álbumes</h3>
          <p className="mt-1 max-w-md text-xs text-zinc-400">
            Prueba limpiar los filtros de búsqueda o color, o sincroniza tu cuenta de Spotify para
            descargar nuevas portadas.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
          {albums.map((album) => (
            <AlbumCard
              key={album.id}
              album={album}
              selected={selectedIds.includes(album.id)}
              onToggleSelect={onToggleSelect}
              onOpenDetail={onOpenDetail}
              onOpenPoster={onOpenPoster}
            />
          ))}
        </div>
      )}

      {/* Floating Selection Bar */}
      {selectedIds.length > 0 && (
        <div className="fixed bottom-5 left-1/2 z-40 flex -translate-x-1/2 items-center gap-3 rounded-2xl border border-emerald-500/40 bg-zinc-950/95 px-4 py-2.5 shadow-2xl shadow-black/80 backdrop-blur-xl">
          <span className="text-xs font-medium text-zinc-200">
            <strong className="text-emerald-300">{selectedIds.length}</strong> seleccionados
          </span>
          <button
            type="button"
            onClick={onGoToCollageWithSelected}
            className="flex items-center gap-1.5 rounded-xl bg-emerald-400 px-3.5 py-1.5 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300"
          >
            <Grid className="h-3.5 w-3.5" />
            <span>Crear Collage</span>
          </button>
          <button
            type="button"
            onClick={onClearSelection}
            className="rounded-lg p-1.5 text-zinc-400 hover:bg-zinc-800 hover:text-white"
            title="Limpiar selección"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
    </div>
  )
}
