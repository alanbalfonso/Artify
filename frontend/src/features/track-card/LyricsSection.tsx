import { Check, Clock, Loader2, PenLine, RefreshCw, Search, Trash2 } from 'lucide-react'
import type { LyricLine, LyricsLookupResponse } from '../../types'

export const MAX_LYRICS = 320
export const MAX_SELECTED_LINES = 5

interface LyricsSectionProps {
  trackName: string
  artistName: string
  lyrics: string
  lyricsMode: 'picker' | 'manual'
  onLyricsModeChange: (mode: 'picker' | 'manual') => void
  lyricsData: LyricsLookupResponse | null
  lyricsLoading: boolean
  lyricsError: string | null
  selectedLineIndices: number[]
  selectionNotice: string | null
  onToggleLyricLine: (line: LyricLine) => void
  onManualLyricsChange: (value: string) => void
  onClearLyrics: () => void
  onRetryLookup: () => void
}

export function LyricsSection({
  trackName,
  artistName,
  lyrics,
  lyricsMode,
  onLyricsModeChange,
  lyricsData,
  lyricsLoading,
  lyricsError,
  selectedLineIndices,
  selectionNotice,
  onToggleLyricLine,
  onManualLyricsChange,
  onClearLyrics,
  onRetryLookup,
}: LyricsSectionProps) {
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center rounded-xl border border-zinc-800 bg-zinc-950 p-0.5 text-[11px]">
          <button
            type="button"
            onClick={() => onLyricsModeChange('picker')}
            className={`flex items-center gap-1 rounded-lg px-2.5 py-1 font-medium transition ${
              lyricsMode === 'picker'
                ? 'bg-emerald-500/20 text-emerald-200'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Search className="h-3 w-3" />
            <span>Seleccionar versos</span>
          </button>
          <button
            type="button"
            onClick={() => onLyricsModeChange('manual')}
            className={`flex items-center gap-1 rounded-lg px-2.5 py-1 font-medium transition ${
              lyricsMode === 'manual'
                ? 'bg-zinc-800 text-zinc-100'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <PenLine className="h-3 w-3" />
            <span>Escribir manual</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          <span className="font-mono text-[10px] text-zinc-500">
            {lyricsMode === 'picker'
              ? `${selectedLineIndices.length}/${MAX_SELECTED_LINES} versos`
              : `${lyrics.length}/${MAX_LYRICS}`}
          </span>
          {lyrics && (
            <button
              type="button"
              onClick={onClearLyrics}
              title="Limpiar letra"
              className="text-zinc-500 transition hover:text-red-300"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {lyricsMode === 'picker' ? (
        <div className="space-y-2">
          <div className="flex items-center justify-between gap-2 text-[11px]">
            {lyricsData?.found && lyricsData.synced ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium text-emerald-300">
                <Clock className="h-3 w-3" />
                <span>Sincronizada con tiempos</span>
              </span>
            ) : lyricsData?.found && !lyricsData.instrumental ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-zinc-700 bg-zinc-900 px-2 py-0.5 text-[10px] font-medium text-zinc-300">
                <span>Letra disponible</span>
              </span>
            ) : (
              <span className="text-[10px] text-zinc-500">Fuente: LRCLIB</span>
            )}

            <button
              type="button"
              onClick={onRetryLookup}
              disabled={lyricsLoading || !trackName.trim() || !artistName.trim()}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-zinc-950 px-2 py-1 text-[10px] font-medium text-zinc-300 transition hover:border-zinc-700 hover:text-white disabled:opacity-40"
            >
              <RefreshCw className={`h-3 w-3 ${lyricsLoading ? 'animate-spin' : ''}`} />
              <span>Buscar letra</span>
            </button>
          </div>

          {lyricsLoading ? (
            <div className="flex items-center justify-center gap-2 rounded-2xl border border-zinc-800 bg-zinc-950 px-4 py-8 text-xs text-zinc-400">
              <Loader2 className="h-4 w-4 animate-spin text-emerald-400" />
              <span>Buscando letra en LRCLIB…</span>
            </div>
          ) : lyricsError ? (
            <div className="space-y-2 rounded-2xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
              <p>{lyricsError}</p>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={onRetryLookup}
                  className="rounded-lg border border-amber-400/40 px-2.5 py-1 text-[11px] font-medium hover:bg-amber-500/20"
                >
                  Reintentar
                </button>
                <button
                  type="button"
                  onClick={() => onLyricsModeChange('manual')}
                  className="rounded-lg bg-zinc-900 px-2.5 py-1 text-[11px] font-medium text-zinc-100 hover:bg-zinc-800"
                >
                  Escribir manual
                </button>
              </div>
            </div>
          ) : lyricsData?.instrumental ? (
            <div className="space-y-2 rounded-2xl border border-dashed border-zinc-800 bg-zinc-950 p-4 text-center text-xs text-zinc-400">
              <p>
                Esta canción es instrumental (modo <em>Now Playing</em> activo).
              </p>
              <button
                type="button"
                onClick={() => onLyricsModeChange('manual')}
                className="rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1 text-[11px] font-medium text-zinc-200 hover:bg-zinc-800"
              >
                Añadir frase manual
              </button>
            </div>
          ) : lyricsData && !lyricsData.found ? (
            <div className="space-y-2 rounded-2xl border border-dashed border-zinc-800 bg-zinc-950 p-4 text-center text-xs text-zinc-400">
              <p>No se encontró letra automática para «{trackName || 'esta canción'}».</p>
              <p className="text-[11px] text-zinc-500">
                Si estás en Biblioteca Local, escribe el nombre exacto de la canción arriba y pulsa{' '}
                <strong>Buscar letra</strong>.
              </p>
              <button
                type="button"
                onClick={() => onLyricsModeChange('manual')}
                className="rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1 text-[11px] font-medium text-zinc-200 hover:bg-zinc-800"
              >
                Escribir manualmente
              </button>
            </div>
          ) : lyricsData && lyricsData.lines.length > 0 ? (
            <>
              <div className="max-h-56 space-y-1 overflow-y-auto rounded-2xl border border-zinc-800 bg-zinc-950 p-2">
                {lyricsData.lines.map((line) => {
                  const isSelected = selectedLineIndices.includes(line.index)
                  return (
                    <button
                      key={line.index}
                      type="button"
                      onClick={() => onToggleLyricLine(line)}
                      className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left text-xs transition ${
                        isSelected
                          ? 'border-emerald-400/60 bg-emerald-500/15 font-medium text-white'
                          : 'border-transparent text-zinc-300 hover:bg-zinc-900 hover:text-white'
                      }`}
                    >
                      <span className="flex items-start gap-2">
                        <span
                          className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border transition ${
                            isSelected
                              ? 'border-emerald-400 bg-emerald-400 text-zinc-950'
                              : 'border-zinc-700 bg-zinc-900/80 text-transparent'
                          }`}
                        >
                          <Check className="h-3 w-3 stroke-[3]" />
                        </span>
                        <span className="leading-snug">{line.text}</span>
                      </span>
                      {line.timestamp_label && (
                        <span
                          className={`shrink-0 font-mono text-[10px] ${
                            isSelected ? 'text-emerald-300' : 'text-zinc-500'
                          }`}
                        >
                          {line.timestamp_label}
                        </span>
                      )}
                    </button>
                  )
                })}
              </div>
              {selectionNotice ? (
                <p className="text-[11px] font-medium text-amber-300">{selectionNotice}</p>
              ) : (
                <p className="text-[10px] text-zinc-500">
                  Toca de 1 a {MAX_SELECTED_LINES} versos para añadirlos a la tarjeta (sin
                  selección se usa el modo <em>Now Playing</em>).
                </p>
              )}
            </>
          ) : (
            <div className="rounded-2xl border border-dashed border-zinc-800 bg-zinc-950 p-4 text-center text-xs text-zinc-500">
              Introduce el título de la canción y el artista para buscar versos automáticamente.
            </div>
          )}
        </div>
      ) : (
        <div>
          <textarea
            rows={4}
            maxLength={MAX_LYRICS}
            value={lyrics}
            onChange={(e) => onManualLyricsChange(e.target.value)}
            placeholder={
              'Escribe tu verso favorito aquí…\nSi lo dejas vacío, se usa el modo Now Playing.'
            }
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 p-3 text-xs text-zinc-100 placeholder-zinc-600 focus:border-emerald-500/60 focus:outline-none"
          />
          <p className="mt-1 text-[10px] text-zinc-500">
            Sin texto se genera una tarjeta centrada estilo <em>Now Playing</em> con portada grande.
          </p>
        </div>
      )}
    </div>
  )
}
