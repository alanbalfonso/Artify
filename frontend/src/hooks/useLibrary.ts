import { useCallback, useEffect, useState } from 'react'
import { downloadAlbumsZip, fetchAlbums, isAbortError } from '../api'
import type { AlbumItem, LibrarySource, SortMode } from '../types'

export function useLibrary(initialSource: LibrarySource = 'auto') {
  const [source, setSource] = useState<LibrarySource>(initialSource)
  const [resolvedSource, setResolvedSource] = useState<'local' | 'spotify'>('local')
  const [albums, setAlbums] = useState<AlbumItem[]>([])
  const [allAlbums, setAllAlbums] = useState<AlbumItem[]>([])
  const [totalCount, setTotalCount] = useState<number>(0)
  const [artists, setArtists] = useState<string[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [downloadingZip, setDownloadingZip] = useState<boolean>(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const [search, setSearch] = useState<string>('')
  const [selectedArtist, setSelectedArtist] = useState<string>('')
  const [colorFamily, setColorFamily] = useState<string>('all')
  const [sortMode, setSortMode] = useState<SortMode>('default')
  const [selectedIds, setSelectedIds] = useState<string[]>([])

  useEffect(() => {
    const controller = new AbortController()
    const timer = setTimeout(() => {
      setLoading(true)
      fetchAlbums({
        source,
        search,
        artist: selectedArtist,
        colorFamily,
        sort: sortMode,
        signal: controller.signal,
      })
        .then((res) => {
          setAlbums(res.items)
          setTotalCount(res.total)
          setArtists(res.artists)
          setResolvedSource(res.source)
          setErrorMessage(null)
          if (!search && !selectedArtist && colorFamily === 'all') {
            setAllAlbums(res.items)
          }
        })
        .catch((err) => {
          if (isAbortError(err)) return
          setErrorMessage(err instanceof Error ? err.message : 'Error cargando álbumes')
        })
        .finally(() => {
          if (!controller.signal.aborted) {
            setLoading(false)
          }
        })
    }, 120)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [source, search, selectedArtist, colorFamily, sortMode])

  useEffect(() => {
    if (allAlbums.length > 0 || loading || totalCount === 0) return
    const controller = new AbortController()
    fetchAlbums({ source, signal: controller.signal })
      .then((res) => setAllAlbums(res.items))
      .catch(() => {})
    return () => controller.abort()
  }, [allAlbums.length, loading, totalCount, source])

  const toggleSelect = useCallback((id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }, [])

  const selectAllVisible = useCallback(() => {
    const visibleIds = albums.map((alb) => alb.id)
    setSelectedIds((prev) => {
      const allSelected = visibleIds.length > 0 && visibleIds.every((id) => prev.includes(id))
      if (allSelected) {
        return prev.filter((id) => !visibleIds.includes(id))
      }
      return Array.from(new Set([...prev, ...visibleIds]))
    })
  }, [albums])

  const clearSelection = useCallback(() => setSelectedIds([]), [])

  const downloadSelectedZip = useCallback(async () => {
    if (selectedIds.length === 0) return
    setDownloadingZip(true)
    setErrorMessage(null)
    try {
      const blob = await downloadAlbumsZip({
        source,
        album_ids: selectedIds,
      })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'artify-portadas.zip'
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Error al generar el archivo ZIP')
    } finally {
      setDownloadingZip(false)
    }
  }, [selectedIds, source])

  const changeSource = useCallback((nextSource: LibrarySource) => {
    setSelectedIds([])
    setSelectedArtist('')
    setAllAlbums([])
    setSource(nextSource)
  }, [])

  const clearError = useCallback(() => setErrorMessage(null), [])

  return {
    source,
    resolvedSource,
    albums,
    allAlbums,
    totalCount,
    artists,
    loading,
    downloadingZip,
    errorMessage,
    clearError,
    search,
    setSearch,
    selectedArtist,
    setSelectedArtist,
    colorFamily,
    setColorFamily,
    sortMode,
    setSortMode,
    selectedIds,
    toggleSelect,
    selectAllVisible,
    clearSelection,
    downloadSelectedZip,
    changeSource,
  }
}
