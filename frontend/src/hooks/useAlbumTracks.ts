import { useEffect, useState } from 'react'
import { fetchAlbumDetail, isAbortError } from '../api'
import type { AlbumItem, LibrarySource, TrackItem } from '../types'

interface UseAlbumTracksResult {
  detail: AlbumItem | null
  tracks: TrackItem[]
  loading: boolean
}

export function useAlbumTracks(
  album: AlbumItem | null,
  source: LibrarySource,
  onHydrated?: (full: AlbumItem) => void
): UseAlbumTracksResult {
  const [fetchedDetail, setFetchedDetail] = useState<AlbumItem | null>(null)
  const [loading, setLoading] = useState<boolean>(false)

  const needsFetch = Boolean(album && album.source === 'spotify' && album.tracks.length === 0)
  const albumId = album?.id ?? ''

  useEffect(() => {
    if (!needsFetch || !albumId) return
    const controller = new AbortController()
    const timer = setTimeout(() => {
      setLoading(true)
      fetchAlbumDetail(albumId, source, controller.signal)
        .then((full) => {
          if (controller.signal.aborted) return
          setFetchedDetail(full)
          onHydrated?.(full)
        })
        .catch((err) => {
          if (isAbortError(err)) return
        })
        .finally(() => {
          if (!controller.signal.aborted) {
            setLoading(false)
          }
        })
    }, 0)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [needsFetch, albumId, source, onHydrated])

  const detail = fetchedDetail && fetchedDetail.id === album?.id ? fetchedDetail : album
  const tracks = detail?.tracks ?? []
  return { detail, tracks, loading: needsFetch && loading }
}
