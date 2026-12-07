import { Download, Grid, Loader2, RefreshCw, Smartphone, Monitor } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { generateCollageBlob } from '../api'
import type { CollageOrder, CollagePreset, LibrarySource } from '../types'

interface CollageStudioProps {
  source: LibrarySource
  selectedIds: string[]
  totalAlbums: number
  onClearSelectedIds: () => void
}

const PRESETS: {
  id: CollagePreset
  label: string
  dims: string
  icon: typeof Grid
}[] = [
  { id: 'grid_3x3', label: 'Grilla 3×3', dims: '1500×1500', icon: Grid },
  { id: 'grid_4x4', label: 'Grilla 4×4', dims: '1600×1600', icon: Grid },
  { id: 'grid_5x5', label: 'Grilla 5×5', dims: '2000×2000', icon: Grid },
  { id: 'wallpaper_16_9', label: 'Wallpaper PC', dims: '1920×1080', icon: Monitor },
  { id: 'wallpaper_9_16', label: 'Móvil / Story', dims: '1080×1920', icon: Smartphone },
]

const ORDERS: { id: CollageOrder; label: string }[] = [
  { id: 'color', label: 'Degradado Arcoíris' },
  { id: 'brightness', label: 'Por Luminosidad' },
  { id: 'default', label: 'Orden Biblioteca' },
  { id: 'random', label: 'Aleatorio' },
]

export function CollageStudio({
  source,
  selectedIds,
  totalAlbums,
  onClearSelectedIds,
}: CollageStudioProps) {
  const [preset, setPreset] = useState<CollagePreset>('grid_3x3')
  const [order, setOrder] = useState<CollageOrder>('color')
  const [gap, setGap] = useState<number>(12)
  const [backgroundColor, setBackgroundColor] = useState<string>('#0B0B0F')
  const [showLabels, setShowLabels] = useState<boolean>(false)
  const [useSelectionOnly, setUseSelectionOnly] = useState<boolean>(selectedIds.length > 0)

  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const [renderTick, setRenderTick] = useState<number>(0)
  const lastUrlRef = useRef<string | null>(null)

  useEffect(() => {
    if (selectedIds.length === 0 && useSelectionOnly) {
      setUseSelectionOnly(false)
    }
  }, [selectedIds.length, useSelectionOnly])

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)

    const timer = setTimeout(() => {
      generateCollageBlob({
        source,
        preset,
        order,
        gap,
        background_color: backgroundColor,
        show_labels: showLabels,
        album_ids: useSelectionOnly && selectedIds.length > 0 ? selectedIds : undefined,
      })
        .then((blob) => {
          if (cancelled) return
          const nextUrl = URL.createObjectURL(blob)
          if (lastUrlRef.current) URL.revokeObjectURL(lastUrlRef.current)
          lastUrlRef.current = nextUrl
          setPreviewUrl(nextUrl)
        })
        .catch((err: Error) => {
          if (!cancelled) setError(err.message)
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }, 180)

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [source, preset, order, gap, backgroundColor, showLabels, useSelectionOnly, selectedIds, renderTick])

  useEffect(() => {
    return () => {
      if (lastUrlRef.current) URL.revokeObjectURL(lastUrlRef.current)
    }
  }, [])

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Controls */}
      <div className="space-y-5 rounded-3xl border border-zinc-800/80 bg-zinc-900/50 p-5 lg:col-span-4">
        <div>
          <h2 className="text-base font-bold text-white">Estudio de Collages</h2>
          <p className="mt-0.5 text-xs text-zinc-400">
            Genera mosaicos y fondos de pantalla HD directamente desde tus portadas.
          </p>
        </div>

        {/* Scope */}
        {selectedIds.length > 0 && (
          <div className="rounded-2xl border border-emerald-500/30 bg-emerald-500/10 p-3">
            <div className="flex items-center justify-between gap-2">
              <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-emerald-200">
                <input
                  type="checkbox"
                  checked={useSelectionOnly}
                  onChange={(e) => setUseSelectionOnly(e.target.checked)}
                  className="accent-emerald-400"
                />
                <span>Usar solo {selectedIds.length} seleccionados</span>
              </label>
              <button
                type="button"
                onClick={onClearSelectedIds}
                className="text-[11px] text-emerald-300/80 underline hover:text-emerald-200"
              >
                Limpiar
              </button>
            </div>
          </div>
        )}

        {/* Presets */}
        <div>
          <label className="mb-2 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Formato
          </label>
          <div className="grid grid-cols-2 gap-2">
            {PRESETS.map((p) => {
              const Icon = p.icon
              const active = preset === p.id
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setPreset(p.id)}
                  className={`flex flex-col items-start rounded-xl border p-2.5 text-left transition ${
                    active
                      ? 'border-emerald-400 bg-emerald-500/15 text-white'
                      : 'border-zinc-800 bg-zinc-950/70 text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                  }`}
                >
                  <div className="flex items-center gap-1.5 text-xs font-semibold">
                    <Icon className="h-3.5 w-3.5 text-emerald-400" />
                    <span>{p.label}</span>
                  </div>
                  <span className="mt-0.5 font-mono text-[10px] text-zinc-500">{p.dims}</span>
                </button>
              )
            })}
          </div>
        </div>

        {/* Ordering */}
        <div>
          <label className="mb-2 block text-xs font-semibold uppercase tracking-wider text-zinc-400">
            Orden visual
          </label>
          <select
            value={order}
            onChange={(e) => setOrder(e.target.value as CollageOrder)}
            className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2.5 text-sm text-zinc-200 focus:border-emerald-500/60 focus:outline-none"
          >
            {ORDERS.map((o) => (
              <option key={o.id} value={o.id}>
                {o.label}
              </option>
            ))}
          </select>
        </div>

        {/* Gap & Background */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <div className="mb-1.5 flex items-center justify-between text-xs text-zinc-400">
              <span>Espaciado</span>
              <span className="font-mono text-zinc-200">{gap}px</span>
            </div>
            <input
              type="range"
              min={0}
              max={32}
              step={2}
              value={gap}
              onChange={(e) => setGap(Number(e.target.value))}
              className="w-full accent-emerald-400"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs text-zinc-400">Fondo</label>
            <div className="flex items-center gap-2 rounded-xl border border-zinc-800 bg-zinc-950 px-2.5 py-1.5">
              <input
                type="color"
                value={backgroundColor}
                onChange={(e) => setBackgroundColor(e.target.value)}
                className="h-6 w-8 cursor-pointer rounded border-0 bg-transparent p-0"
              />
              <span className="font-mono text-xs text-zinc-300 uppercase">{backgroundColor}</span>
            </div>
          </div>
        </div>

        {/* Labels toggle */}
        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-zinc-800 bg-zinc-950/60 px-3.5 py-2.5 text-xs text-zinc-300">
          <span>Mostrar nombre y artista en cada portada</span>
          <input
            type="checkbox"
            checked={showLabels}
            onChange={(e) => setShowLabels(e.target.checked)}
            className="h-4 w-4 accent-emerald-400"
          />
        </label>

        {/* Actions */}
        <div className="flex gap-2.5 pt-2">
          <button
            type="button"
            onClick={() => setRenderTick((t) => t + 1)}
            disabled={loading}
            className="flex items-center justify-center gap-1.5 rounded-xl border border-zinc-700 bg-zinc-900 px-3.5 py-2.5 text-xs font-semibold text-zinc-200 transition hover:bg-zinc-800 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Regenerar</span>
          </button>

          {previewUrl && (
            <a
              href={previewUrl}
              download={`artify-${preset}.png`}
              className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-emerald-400 px-4 py-2.5 text-xs font-semibold text-zinc-950 transition hover:bg-emerald-300"
            >
              <Download className="h-4 w-4" />
              <span>Descargar PNG</span>
            </a>
          )}
        </div>

        <p className="text-[11px] text-zinc-500">
          Biblioteca activa: {useSelectionOnly ? selectedIds.length : totalAlbums} álbumes.
        </p>
      </div>

      {/* Preview Canvas */}
      <div className="flex min-h-[480px] flex-col items-center justify-center rounded-3xl border border-zinc-800/80 bg-zinc-950/80 p-6 lg:col-span-8">
        {error ? (
          <div className="rounded-2xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">
            {error}
          </div>
        ) : loading && !previewUrl ? (
          <div className="flex flex-col items-center gap-3 text-zinc-400">
            <Loader2 className="h-8 w-8 animate-spin text-emerald-400" />
            <span className="text-xs">Renderizando collage en alta resolución…</span>
          </div>
        ) : previewUrl ? (
          <div className="relative flex max-h-[75vh] w-full items-center justify-center">
            <img
              src={previewUrl}
              alt="Vista previa del collage"
              className={`max-h-[73vh] max-w-full rounded-xl border border-zinc-800 object-contain shadow-2xl transition ${
                loading ? 'opacity-60' : 'opacity-100'
              }`}
            />
            {loading && (
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="flex items-center gap-2 rounded-full bg-black/80 px-4 py-2 text-xs text-white backdrop-blur">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-400" />
                  Actualizando…
                </span>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </div>
  )
}
