import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { LyricsSection } from './LyricsSection'

const SAMPLE_LYRICS = {
  found: true,
  instrumental: false,
  synced: true,
  track_name: 'Nights',
  artist_name: 'Frank Ocean',
  source: 'lrclib',
  lines: [
    { index: 0, text: 'Primer verso', timestamp_ms: 10000, timestamp_label: '0:10' },
    { index: 1, text: 'Segundo verso', timestamp_ms: 15000, timestamp_label: '0:15' },
  ],
}

describe('LyricsSection', () => {
  it('renders synced lyric lines and handles line toggle and mode switch', () => {
    const onToggleLyricLine = vi.fn()
    const onLyricsModeChange = vi.fn()

    render(
      <LyricsSection
        trackName="Nights"
        artistName="Frank Ocean"
        lyrics="Primer verso"
        lyricsMode="picker"
        onLyricsModeChange={onLyricsModeChange}
        lyricsData={SAMPLE_LYRICS}
        lyricsLoading={false}
        lyricsError={null}
        selectedLineIndices={[0]}
        selectionNotice={null}
        onToggleLyricLine={onToggleLyricLine}
        onManualLyricsChange={vi.fn()}
        onClearLyrics={vi.fn()}
        onRetryLookup={vi.fn()}
      />
    )

    expect(screen.getByText('Sincronizada con tiempos')).toBeInTheDocument()
    expect(screen.getByText('1/5 versos')).toBeInTheDocument()

    fireEvent.click(screen.getByText('Segundo verso'))
    expect(onToggleLyricLine).toHaveBeenCalledWith(SAMPLE_LYRICS.lines[1])

    fireEvent.click(screen.getByText('Escribir manual'))
    expect(onLyricsModeChange).toHaveBeenCalledWith('manual')
  })

  it('shows selection limit notice when provided', () => {
    render(
      <LyricsSection
        trackName="Nights"
        artistName="Frank Ocean"
        lyrics=""
        lyricsMode="picker"
        onLyricsModeChange={vi.fn()}
        lyricsData={SAMPLE_LYRICS}
        lyricsLoading={false}
        lyricsError={null}
        selectedLineIndices={[0, 1]}
        selectionNotice="Máximo 5 versos (320 caracteres) por tarjeta."
        onToggleLyricLine={vi.fn()}
        onManualLyricsChange={vi.fn()}
        onClearLyrics={vi.fn()}
        onRetryLookup={vi.fn()}
      />
    )

    expect(screen.getByText('Máximo 5 versos (320 caracteres) por tarjeta.')).toBeInTheDocument()
  })
})
