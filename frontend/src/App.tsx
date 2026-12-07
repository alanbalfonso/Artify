import { useCallback, useEffect, useState } from 'react'
import { fetchAlbums, fetchAuthStatus, logoutSpotify, syncSpotifyLibrary } from './api'
import { AlbumModal } from './components/AlbumModal'
import { CollageStudio } from './components/CollageStudio'
import { GalleryView } from './components/GalleryView'
import { Navbar } from './components/Navbar'
import { PosterStudio } from './components/PosterStudio'
import type { ActiveTab, AlbumItem, AuthStatus, LibrarySource, SortMode } from './types'

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('gallery')
  const [authStatus, setAuthStatus] = useState<AuthStatus | null>(null)
  const [source, setSource] = useState<LibrarySource>('auto')
  const [resolvedSource, setResolvedSource] = useState<'local' | 'spotify'>('local')

  const [albums, setAlbums] = useState<AlbumItem[]>([])
  const [allAlbums, setAllAlbums] = useState<AlbumItem[]>([])
  const [totalCount, setTotalCount] = useState<number>(0)
  const [artists, setArtists] = useState<string[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [syncing, setSyncing] = useState<boolean>(false)
  const [banner, setBanner] = useState<{ type: 'info' | 'error'; text: string } | null>(null)

  // Filters
  const [search, setSearch] = useState<string>('')
  const [selectedArtist, setSelectedArtist] = useState<string>('')
  const [colorFamily, setColorFamily] = useState<string>('all')
  const [sortMode, setSortMode] = useState<SortMode>('default')

  // Selection & modals
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [modalAlbum, setModalAlbum] = useState<AlbumItem | null>(null)
  const [posterAlbumId, setPosterAlbumId] = useState<string | null>(null)

  const refreshStatus = useCallback(async () => {
    try {
      const status = await fetchAuthStatus()
      setAuthStatus(status)
    } catch {
      // ignore initial status failure
    }
  }, [])

  const loadAlbums = useCallback(
    async (refreshSpotify = false) => {
      setLoading(true)
      try {
        const res = await fetchAlbums({
          source,
          search,
          artist: selectedArtist,
          colorFamily,
          sort: sortMode,
          refresh: refreshSpotify,
        })
        setAlbums(res.items)
        setTotalCount(res.total)
        setArtists(res.artists)
        setResolvedSource(res.source)
        if (!search && !selectedArtist && colorFamily === 'all') {
          setAllAlbums(res.items)
        }
      } catch (err) {
        setBanner({
          type: 'error',
          text: err instanceof Error ? err.message : 'Error cargando álbumes',
        })
      } finally {
        setLoading(false)
      }
    },
    [source, search, selectedArtist, colorFamily, sortMode]
  )

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    if (params.get('connected') === '1') {
      setBanner({ type: 'info', text: 'Cuenta de Spotify conectada correctamente.' })
      window.history.replaceState({}, '', '/')
    } else if (params.get('auth_error')) {
      setBanner({
        type: 'error',
        text: `No se pudo iniciar sesión en Spotify (${params.get('auth_error')}). Puedes seguir usando tu Biblioteca Local.`,
      })
      window.history.replaceState({}, '', '/')
    }
    refreshStatus()
  }, [refreshStatus])

  useEffect(() => {
    const timer = setTimeout(() => {
      loadAlbums(false)
    }, 120)
    return () => clearTimeout(timer)
  }, [loadAlbums])

  // Keep full album list loaded for PosterStudio dropdown even if filters are active
  useEffect(() => {
    if (allAlbums.length === 0 && !loading && totalCount > 0) {
      fetchAlbums({ source })
        .then((res) => setAllAlbums(res.items))
        .catch(() => {})
    }
  }, [allAlbums.length, loading, totalCount, source])

  const handleToggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  const handleOpenPoster = (album: AlbumItem) => {
    setModalAlbum(null)
    setPosterAlbumId(album.id)
    setActiveTab('poster')
  }

  const handleSync = async () => {
    setSyncing(true)
    try {
      const result = await syncSpotifyLibrary(false)
      setBanner({
        type: 'info',
        text: `Sincronización completa (${result.total_spotify_albums} álbumes): ${result.downloaded} nuevas, ${result.updated} actualizadas, ${result.skipped} sin cambios.`,
      })
      await refreshStatus()
      await loadAlbums(true)
    } catch (err) {
      setBanner({
        type: 'error',
        text: err instanceof Error ? err.message : 'Error al sincronizar biblioteca',
      })
    } finally {
      setSyncing(false)
    }
  }

  const handleLogout = async () => {
    await logoutSpotify()
    setSource('local')
    setSelectedIds([])
    await refreshStatus()
    setBanner({ type: 'info', text: 'Sesión de Spotify cerrada.' })
  }

  const handleSourceChange = (nextSource: LibrarySource) => {
    setSelectedIds([])
    setSelectedArtist('')
    setSource(nextSource)
  }

  return (
    <div className="min-h-screen bg-[#09090d] text-zinc-100">
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        authStatus={authStatus}
        source={source}
        onSourceChange={handleSourceChange}
        resolvedSource={resolvedSource}
        syncing={syncing}
        onSync={handleSync}
        onLogout={handleLogout}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {banner && (
          <div
            className={`mb-5 flex items-center justify-between rounded-2xl border px-4 py-3 text-xs sm:text-sm ${
              banner.type === 'error'
                ? 'border-red-500/30 bg-red-500/10 text-red-200'
                : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
            }`}
          >
            <span>{banner.text}</span>
            <button
              type="button"
              onClick={() => setBanner(null)}
              className="ml-4 text-xs opacity-70 hover:opacity-100"
            >
              Cerrar
            </button>
          </div>
        )}

        {activeTab === 'gallery' && (
          <GalleryView
            albums={albums}
            totalCount={totalCount}
            artists={artists}
            loading={loading}
            search={search}
            onSearchChange={setSearch}
            selectedArtist={selectedArtist}
            onArtistChange={setSelectedArtist}
            colorFamily={colorFamily}
            onColorFamilyChange={setColorFamily}
            sortMode={sortMode}
            onSortModeChange={setSortMode}
            selectedIds={selectedIds}
            onToggleSelect={handleToggleSelect}
            onClearSelection={() => setSelectedIds([])}
            onGoToCollageWithSelected={() => setActiveTab('collage')}
            onOpenDetail={setModalAlbum}
            onOpenPoster={handleOpenPoster}
          />
        )}

        {activeTab === 'collage' && (
          <CollageStudio
            source={source}
            selectedIds={selectedIds}
            totalAlbums={totalCount}
            onClearSelectedIds={() => setSelectedIds([])}
          />
        )}

        {activeTab === 'poster' && (
          <PosterStudio
            albums={allAlbums.length > 0 ? allAlbums : albums}
            source={source}
            initialAlbumId={posterAlbumId}
          />
        )}
      </main>

      <AlbumModal
        album={modalAlbum}
        source={source}
        onClose={() => setModalAlbum(null)}
        onCreatePoster={handleOpenPoster}
      />
    </div>
  )
}

export default App
