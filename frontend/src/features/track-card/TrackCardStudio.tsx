import { Download, Music2 } from 'lucide-react'
import { useCallback, useMemo, useRef, useState } from 'react'
import { generateTrackCardBlob } from '../../api'
import { StudioPreviewPane } from '../../components/StudioPreviewPane'
import { useAlbumTracks } from '../../hooks/useAlbumTracks'
import { useBlobPreview } from '../../hooks/useBlobPreview'
import { useTrackLyrics } from '../../hooks/useTrackLyrics'
import type {
  AlbumItem,
  LibrarySource,
  LyricLine,
  TrackCardFormat,
  TrackCardTheme,
  TrackItem,
} from '../../types'
import {
  computeProgressTimestamp,
  formatDurationMs,
  sanitizeDownloadFilename,
} from '../../utils/format'
import { LyricsSection, MAX_LYRICS, MAX_SELECTED_LINES } from './LyricsSection'
import { TrackCardStyleControls } from './TrackCardStyleControls'

interface TrackCardStudioProps {
  albums: AlbumItem[]
  source: LibrarySource
  initialAlbumId: string | null
  initialTrack?: TrackItem | null
}

export function TrackCardStudio({
  albums,
  source,
  initialAlbumId,
  initialTrack = null,
}: TrackCardStudioProps) {
  const initialAlbum = useMemo(() => {
    if (initialAlbumId) {
      const found = albums.find((a) => a.id === initialAlbumId)
      if (found) return found
    }
    return albums[0] ?? null
  }, [albums, initialAlbumId])

  const defaultTrack = initialTrack ?? initialAlbum?.tracks[0] ?? null

  const [selectedAlbumId, setSelectedAlbumId] = useState<string>(initialAlbum?.id ?? '')
  const [selectedTrackKey, setSelectedTrackKey] = useState<string>(
    defaultTrack ? String(defaultTrack.number) : 'custom'
  )
  const [format, setFormat] = useState<TrackCardFormat>('square')
  const [theme, setTheme] = useState<TrackCardTheme>('glass')

  const [trackName, setTrackName] = useState<string>(
    defaultTrack?.name ?? initialAlbum?.name ?? ''
  )
  const [artistName, setArtistName] = useState<string>(initialAlbum?.artist ?? '')
  const [albumName, setAlbumName] = useState<string>(initialAlbum?.name ?? '')
  const [lyrics, setLyrics] = useState<string>('')
  const [lyricsMode, setLyricsMode] = useState<'picker' | 'manual'>('picker')
  const [selectedLineIndices, setSelectedLineIndices] = useState<number[]>([])
  const [selectionNotice, setSelectionNotice] = useState<string | null>(null)
  const [timestampCurrent, setTimestampCurrent] = useState<string>(
    defaultTrack?.duration_ms ? computeProgressTimestamp(defaultTrack.duration_ms) : '1:18'
  )
  const [durationLabel, setDurationLabel] = useState<string>(
    formatDurationMs(defaultTrack?.duration_ms, '3:30')
  )
  const [showWaveform, setShowWaveform] = useState<boolean>(true)
  const [showPalette, setShowPalette] = useState<boolean>(true)
  const userEditedTrackRef = useRef<boolean>(Boolean(initialTrack))

  const effectiveAlbumId = selectedAlbumId || albums[0]?.id || ''
  const activeAlbum = useMemo(
    () => albums.find((a) => a.id === effectiveAlbumId) ?? null,
    [albums, effectiveAlbumId]
  )

  const handleHydratedTracks = useCallback((full: AlbumItem) => {
    if (!userEditedTrackRef.current && full.tracks.length > 0) {
      const first = full.tracks[0]
      setSelectedTrackKey(String(first.number))
      setTrackName(first.name)
      setDurationLabel(formatDurationMs(first.duration_ms, '3:30'))
      setTimestampCurrent(computeProgressTimestamp(first.duration_ms))
    }
  }, [])

  const { tracks: availableTracks } = useAlbumTracks(activeAlbum, source, handleHydratedTracks)

  const { lyricsData, lyricsLoading, lyricsError, retry: retryLyrics, reset: resetLyrics } =
    useTrackLyrics({
      trackName,
      artistName,
      albumName,
      durationLabel,
    })

  const previewParams = useMemo(
    () => ({
      source,
      album_id: effectiveAlbumId,
      format,
      theme,
      track_name: trackName.trim() || undefined,
      artist_name: artistName.trim() || undefined,
      album_name: albumName.trim() || undefined,
      lyrics: lyrics.trim() || undefined,
      timestamp_current: timestampCurrent.trim() || undefined,
      duration_label: durationLabel.trim() || undefined,
      show_waveform: showWaveform,
      show_palette: showPalette,
    }),
    [
      source,
      effectiveAlbumId,
      format,
      theme,
      trackName,
      artistName,
      albumName,
      lyrics,
      timestampCurrent,
      durationLabel,
      showWaveform,
      showPalette,
    ]
  )

  const { previewUrl, loading, error } = useBlobPreview(
    previewParams,
    Boolean(effectiveAlbumId),
    generateTrackCardBlob,
    240
  )

  const clearLyricsSelection = () => {
    setSelectedLineIndices([])
    setSelectionNotice(null)
    setLyrics('')
  }

  const handleToggleLyricLine = (line: LyricLine) => {
    if (!lyricsData) return
    const exists = selectedLineIndices.includes(line.index)
    const candidateIndices = exists
      ? selectedLineIndices.filter((idx) => idx !== line.index)
      : [...selectedLineIndices, line.index].sort((a, b) => a - b)

    const lineByIndex = new Map(lyricsData.lines.map((l) => [l.index, l]))
    const candidateLines = candidateIndices
      .map((idx) => lineByIndex.get(idx))
      .filter((item): item is LyricLine => Boolean(item))

    const joined = candidateLines.map((item) => item.text).join('\n')
    if (!exists && (candidateLines.length > MAX_SELECTED_LINES || joined.length > MAX_LYRICS)) {
      setSelectionNotice(
        `Máximo ${MAX_SELECTED_LINES} versos (${MAX_LYRICS} caracteres) por tarjeta.`
      )
      return
    }

    setSelectionNotice(null)
    setSelectedLineIndices(candidateIndices)
    setLyrics(joined)

    if (candidateLines.length > 0 && candidateLines[0].timestamp_label) {
      setTimestampCurrent(candidateLines[0].timestamp_label)
    }
  }

  const handleAlbumChange = (nextAlbumId: string) => {
    const alb = albums.find((a) => a.id === nextAlbumId)
    setSelectedAlbumId(nextAlbumId)
    resetLyrics()
    clearLyricsSelection()
    userEditedTrackRef.current = false
    if (!alb) return
    setArtistName(alb.artist)
    setAlbumName(alb.name)
    if (alb.tracks.length > 0) {
      const first = alb.tracks[0]
      setSelectedTrackKey(String(first.number))
      setTrackName(first.name)
      setDurationLabel(formatDurationMs(first.duration_ms, '3:30'))
      setTimestampCurrent(computeProgressTimestamp(first.duration_ms))
    } else {
      setSelectedTrackKey('custom')
      setTrackName(alb.name)
      setDurationLabel('3:30')
      setTimestampCurrent('1:18')
    }
  }

  const handleTrackSelect = (trackNumberStr: string) => {
    setSelectedTrackKey(trackNumberStr)
    clearLyricsSelection()
    resetLyrics()
    userEditedTrackRef.current = true
    if (trackNumberStr === 'custom') return
    const found = availableTracks.find((t) => String(t.number) === trackNumberStr)
    if (found) {
      setTrackName(found.name)
      setDurationLabel(formatDurationMs(found.duration_ms, '3:30'))
      setTimestampCurrent(computeProgressTimestamp(found.duration_ms))
    }
  }

  if (albums.length === 0) {
    return (
      <div className="rounded-3xl border border-dashed border-zinc-800 p-12 text-center text-sm text-zinc-400">
        No hay álbumes disponibles para crear una tarjeta.
      </div>
    )
  }

  const downloadFilename = `track-card-${sanitizeDownloadFilename(trackName || albumName || 'artify')}.png`

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="space-y-4 rounded-3xl border border-zinc-800/80 bg-zinc-900/50 p-5 lg:col-span-5">
        <div className="flex items-center gap-2">
          <Music2 className="h-4 w-4 text-emerald-400" />
          <h2 className="text-base font-bold text-white">Estudio Track &amp; Lyric Card</h2>
        </div>

        <TrackCardStyleControls
          albums={albums}
          effectiveAlbumId={effectiveAlbumId}
          onAlbumChange={handleAlbumChange}
          availableTracks={availableTracks}
          selectedTrackKey={selectedTrackKey}
          onTrackSelect={handleTrackSelect}
          format={format}
          onFormatChange={setFormat}
          theme={theme}
          onThemeChange={setTheme}
          trackName={trackName}
          onTrackNameChange={(value) => {
            userEditedTrackRef.current = true
            setSelectedTrackKey('custom')
            setTrackName(value)
          }}
          artistName={artistName}
          onArtistNameChange={setArtistName}
        />

        <LyricsSection
          trackName={trackName}
          artistName={artistName}
          lyrics={lyrics}
          lyricsMode={lyricsMode}
          onLyricsModeChange={setLyricsMode}
          lyricsData={lyricsData}
          lyricsLoading={lyricsLoading}
          lyricsError={lyricsError}
          selectedLineIndices={selectedLineIndices}
          selectionNotice={selectionNotice}
          onToggleLyricLine={handleToggleLyricLine}
          onManualLyricsChange={(value) => {
            setSelectedLineIndices([])
            setSelectionNotice(null)
            setLyrics(value)
          }}
          onClearLyrics={clearLyricsSelection}
          onRetryLookup={retryLyrics}
        />

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1 block text-xs text-zinc-400">Marca de tiempo</label>
            <input
              type="text"
              maxLength={12}
              value={timestampCurrent}
              onChange={(e) => setTimestampCurrent(e.target.value)}
              placeholder="1:18"
              className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 font-mono text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-zinc-400">Duración</label>
            <input
              type="text"
              maxLength={12}
              value={durationLabel}
              onChange={(e) => setDurationLabel(e.target.value)}
              placeholder="3:42"
              className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 font-mono text-xs text-zinc-100 focus:border-emerald-500/60 focus:outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-300">
            <span>Onda de audio</span>
            <input
              type="checkbox"
              checked={showWaveform}
              onChange={(e) => setShowWaveform(e.target.checked)}
              className="h-4 w-4 accent-emerald-400"
            />
          </label>
          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-300">
            <span>Paleta de color</span>
            <input
              type="checkbox"
              checked={showPalette}
              onChange={(e) => setShowPalette(e.target.checked)}
              className="h-4 w-4 accent-emerald-400"
            />
          </label>
        </div>

        {previewUrl && (
          <a
            href={previewUrl}
            download={downloadFilename}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-400 px-4 py-3 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300"
          >
            <Download className="h-4 w-4" />
            <span>
              Descargar Tarjeta HD ({format === 'square' ? '1080×1080' : '1080×1920'})
            </span>
          </a>
        )}
      </div>

      <StudioPreviewPane
        previewUrl={previewUrl}
        loading={loading}
        error={error}
        alt="Vista previa de la tarjeta de canción"
        loadingLabel="Renderizando tarjeta en alta resolución…"
      />
    </div>
  )
}
