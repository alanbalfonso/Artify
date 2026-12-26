import { useCallback, useEffect, useState } from 'react'
import { fetchTrackLyrics, isAbortError } from '../api'
import type { LyricsLookupResponse } from '../types'
import { parseDurationSeconds } from '../utils/format'

interface UseTrackLyricsArgs {
  trackName: string
  artistName: string
  albumName: string
  durationLabel: string
}

export function useTrackLyrics({
  trackName,
  artistName,
  albumName,
  durationLabel,
}: UseTrackLyricsArgs) {
  const [lyricsData, setLyricsData] = useState<LyricsLookupResponse | null>(null)
  const [lyricsLoading, setLyricsLoading] = useState<boolean>(false)
  const [lyricsError, setLyricsError] = useState<string | null>(null)
  const [lookupNonce, setLookupNonce] = useState<number>(0)

  const cleanTrack = trackName.trim()
  const cleanArtist = artistName.trim()
  const cleanAlbum = albumName.trim()
  const durationSeconds = parseDurationSeconds(durationLabel)

  useEffect(() => {
    if (!cleanTrack || !cleanArtist) return
    const controller = new AbortController()
    const timer = setTimeout(() => {
      setLyricsLoading(true)
      setLyricsError(null)
      fetchTrackLyrics({
        track_name: cleanTrack,
        artist_name: cleanArtist,
        album_name: cleanAlbum || undefined,
        duration_seconds: durationSeconds,
        signal: controller.signal,
      })
        .then((res) => {
          if (controller.signal.aborted) return
          setLyricsData(res)
        })
        .catch((err: unknown) => {
          if (controller.signal.aborted || isAbortError(err)) return
          setLyricsError(err instanceof Error ? err.message : 'Error al buscar letras')
          setLyricsData(null)
        })
        .finally(() => {
          if (!controller.signal.aborted) {
            setLyricsLoading(false)
          }
        })
    }, 350)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [cleanTrack, cleanArtist, cleanAlbum, durationSeconds, lookupNonce])

  const retry = useCallback(() => setLookupNonce((n) => n + 1), [])
  const reset = useCallback(() => {
    setLyricsData(null)
    setLyricsError(null)
  }, [])

  return {
    lyricsData,
    lyricsLoading,
    lyricsError,
    retry,
    reset,
  }
}
