import { Loader2 } from 'lucide-react'

interface StudioPreviewPaneProps {
  previewUrl: string | null
  loading: boolean
  error: string | null
  alt: string
  loadingLabel: string
  imageClassName?: string
}

export function StudioPreviewPane({
  previewUrl,
  loading,
  error,
  alt,
  loadingLabel,
  imageClassName = 'max-h-[78vh] w-auto rounded-2xl border border-zinc-800 shadow-2xl transition',
}: StudioPreviewPaneProps) {
  return (
    <div className="flex min-h-[540px] flex-col items-center justify-center rounded-3xl border border-zinc-800/80 bg-zinc-950/80 p-6 lg:col-span-7">
      {error ? (
        <div className="rounded-2xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">
          {error}
        </div>
      ) : loading && !previewUrl ? (
        <div className="flex flex-col items-center gap-3 text-zinc-400">
          <Loader2 className="h-8 w-8 animate-spin text-emerald-400" />
          <span className="text-xs">{loadingLabel}</span>
        </div>
      ) : previewUrl ? (
        <div className="relative flex w-full items-center justify-center">
          <img
            src={previewUrl}
            alt={alt}
            className={`${imageClassName} ${loading ? 'opacity-65' : 'opacity-100'}`}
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
  )
}
