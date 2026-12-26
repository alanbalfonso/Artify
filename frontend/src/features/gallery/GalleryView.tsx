import { Disc3, Download, Loader2, X } from 'lucide-react'
import type { AlbumItem, SortMode } from '../../types'
import { AlbumCard } from './AlbumCard'
import { GalleryControls } from './GalleryControls'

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
  downloadingZip: boolean
  onToggleSelect: (id: string) => void
  onSelectAllVisible: () => void
  onClearSelection: () => void
  onDownloadZip: () => void
  onOpenDetail: (album: AlbumItem) => void
  onOpenTrackCard: (album: AlbumItem) => void
  onOpenPoster: (album: AlbumItem) => void
}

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
  downloadingZip,
  onToggleSelect,
  onSelectAllVisible,
  onClearSelection,
  onDownloadZip,
  onOpenDetail,
  onOpenTrackCard,
  onOpenPoster,
}: GalleryViewProps) {
  const allVisibleSelected =
    albums.length > 0 && albums.every((alb) => selectedIds.includes(alb.id))
  const selectionMode = selectedIds.length > 0

  return (
    <div className="space-y-6">
      <GalleryControls
        visibleCount={albums.length}
        totalCount={totalCount}
        artists={artists}
        search={search}
        onSearchChange={onSearchChange}
        selectedArtist={selectedArtist}
        onArtistChange={onArtistChange}
        colorFamily={colorFamily}
        onColorFamilyChange={onColorFamilyChange}
        sortMode={sortMode}
        onSortModeChange={onSortModeChange}
        allVisibleSelected={allVisibleSelected}
        onSelectAllVisible={onSelectAllVisible}
      />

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
            Prueba limpiar los filtros de búsqueda o color, o conecta tu cuenta de Spotify para
            explorar tu biblioteca.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
          {albums.map((album) => (
            <AlbumCard
              key={album.id}
              album={album}
              selected={selectedIds.includes(album.id)}
              selectionMode={selectionMode}
              onToggleSelect={onToggleSelect}
              onOpenDetail={onOpenDetail}
              onOpenTrackCard={onOpenTrackCard}
              onOpenPoster={onOpenPoster}
            />
          ))}
        </div>
      )}

      {selectedIds.length > 0 && (
        <div className="fixed bottom-5 left-1/2 z-40 flex -translate-x-1/2 items-center gap-2.5 rounded-2xl border border-emerald-500/40 bg-zinc-950/95 px-4 py-2.5 shadow-2xl shadow-black/80 backdrop-blur-xl">
          <span className="pr-1 text-xs font-medium text-zinc-200">
            <strong className="text-emerald-300">{selectedIds.length}</strong>{' '}
            {selectedIds.length === 1 ? 'seleccionado' : 'seleccionados'}
          </span>
          <button
            type="button"
            onClick={onDownloadZip}
            disabled={downloadingZip}
            className="flex items-center gap-1.5 rounded-xl bg-emerald-400 px-3.5 py-1.5 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300 disabled:opacity-60"
          >
            {downloadingZip ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            <span>{downloadingZip ? 'Generando .ZIP…' : 'Descargar .ZIP'}</span>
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
