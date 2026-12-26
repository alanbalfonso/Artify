import { useEffect, useState } from 'react'
import { ErrorBoundary } from './components/ErrorBoundary'
import { Navbar } from './components/Navbar'
import { AlbumModal } from './features/gallery/AlbumModal'
import { GalleryView } from './features/gallery/GalleryView'
import { PosterStudio } from './features/poster/PosterStudio'
import { TrackCardStudio } from './features/track-card/TrackCardStudio'
import { useAuth } from './hooks/useAuth'
import { useLibrary } from './hooks/useLibrary'
import type { ActiveTab, AlbumItem, TrackItem } from './types'

const VALID_TABS: readonly ActiveTab[] = ['gallery', 'track-card', 'poster']

function readTabFromHash(): ActiveTab {
  if (typeof window === 'undefined') return 'gallery'
  const raw = window.location.hash.replace(/^#/, '') as ActiveTab
  return VALID_TABS.includes(raw) ? raw : 'gallery'
}

export function App() {
  const { authStatus, initialSource, authError, clearAuthError, logout } = useAuth()
  const library = useLibrary(initialSource)

  const [activeTab, setActiveTab] = useState<ActiveTab>(readTabFromHash)
  const [modalAlbum, setModalAlbum] = useState<AlbumItem | null>(null)
  const [posterAlbumId, setPosterAlbumId] = useState<string | null>(null)
  const [trackCardAlbumId, setTrackCardAlbumId] = useState<string | null>(null)
  const [trackCardTrack, setTrackCardTrack] = useState<TrackItem | null>(null)

  useEffect(() => {
    const handleHashChange = () => setActiveTab(readTabFromHash())
    window.addEventListener('hashchange', handleHashChange)
    return () => window.removeEventListener('hashchange', handleHashChange)
  }, [])

  const changeTab = (nextTab: ActiveTab) => {
    setActiveTab(nextTab)
    const nextHash = `#${nextTab}`
    if (window.location.hash !== nextHash) {
      window.history.replaceState({}, '', `${window.location.pathname}${window.location.search}${nextHash}`)
    }
  }

  const handleOpenTrackCard = (album: AlbumItem, track?: TrackItem) => {
    setModalAlbum(null)
    setTrackCardAlbumId(album.id)
    setTrackCardTrack(track ?? null)
    changeTab('track-card')
  }

  const handleOpenPoster = (album: AlbumItem) => {
    setModalAlbum(null)
    setPosterAlbumId(album.id)
    changeTab('poster')
  }

  const handleLogout = async () => {
    await logout()
    library.changeSource('local')
  }

  const bannerError = library.errorMessage ?? authError
  const dismissError = () => {
    if (library.errorMessage) library.clearError()
    if (authError) clearAuthError()
  }

  const studioAlbums = library.allAlbums.length > 0 ? library.allAlbums : library.albums

  return (
    <ErrorBoundary>
      <div className="min-h-screen bg-[#09090d] text-zinc-100">
        <Navbar
          activeTab={activeTab}
          onTabChange={changeTab}
          authStatus={authStatus}
          source={library.source}
          onSourceChange={library.changeSource}
          resolvedSource={library.resolvedSource}
          onLogout={handleLogout}
        />

        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
          {bannerError && (
            <div className="mb-5 flex items-center justify-between rounded-2xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-200 sm:text-sm">
              <span>{bannerError}</span>
              <button
                type="button"
                onClick={dismissError}
                className="ml-4 text-xs opacity-70 hover:opacity-100"
              >
                Cerrar
              </button>
            </div>
          )}

          {activeTab === 'gallery' && (
            <GalleryView
              albums={library.albums}
              totalCount={library.totalCount}
              artists={library.artists}
              loading={library.loading}
              search={library.search}
              onSearchChange={library.setSearch}
              selectedArtist={library.selectedArtist}
              onArtistChange={library.setSelectedArtist}
              colorFamily={library.colorFamily}
              onColorFamilyChange={library.setColorFamily}
              sortMode={library.sortMode}
              onSortModeChange={library.setSortMode}
              selectedIds={library.selectedIds}
              downloadingZip={library.downloadingZip}
              onToggleSelect={library.toggleSelect}
              onSelectAllVisible={library.selectAllVisible}
              onClearSelection={library.clearSelection}
              onDownloadZip={library.downloadSelectedZip}
              onOpenDetail={setModalAlbum}
              onOpenTrackCard={handleOpenTrackCard}
              onOpenPoster={handleOpenPoster}
            />
          )}

          {activeTab === 'track-card' && (
            <TrackCardStudio
              key={`${trackCardAlbumId ?? 'default'}-${trackCardTrack?.number ?? 'custom'}`}
              albums={studioAlbums}
              source={library.source}
              initialAlbumId={trackCardAlbumId}
              initialTrack={trackCardTrack}
            />
          )}

          {activeTab === 'poster' && (
            <PosterStudio
              key={posterAlbumId ?? 'default'}
              albums={studioAlbums}
              source={library.source}
              initialAlbumId={posterAlbumId}
            />
          )}
        </main>

        {modalAlbum && (
          <AlbumModal
            key={modalAlbum.id}
            album={modalAlbum}
            source={library.source}
            onClose={() => setModalAlbum(null)}
            onCreateTrackCard={handleOpenTrackCard}
            onCreatePoster={handleOpenPoster}
          />
        )}
      </div>
    </ErrorBoundary>
  )
}

export default App
