import { Disc3, FolderOpen, Grid, HelpCircle, LogOut, RefreshCw, Sparkles, X } from 'lucide-react'
import { useState } from 'react'
import type { ActiveTab, AuthStatus, LibrarySource } from '../types'

interface NavbarProps {
  activeTab: ActiveTab
  onTabChange: (tab: ActiveTab) => void
  authStatus: AuthStatus | null
  source: LibrarySource
  onSourceChange: (src: LibrarySource) => void
  resolvedSource: 'local' | 'spotify'
  syncing: boolean
  onSync: () => void
  onLogout: () => void
}

export function Navbar({
  activeTab,
  onTabChange,
  authStatus,
  source,
  onSourceChange,
  resolvedSource,
  syncing,
  onSync,
  onLogout,
}: NavbarProps) {
  const [showSetupHelp, setShowSetupHelp] = useState(false)

  const tabs: { id: ActiveTab; label: string; icon: typeof Disc3 }[] = [
    { id: 'gallery', label: 'Galería', icon: Disc3 },
    { id: 'collage', label: 'Collages & Wallpapers', icon: Grid },
    { id: 'poster', label: 'Póster Vinilo', icon: Sparkles },
  ]

  const isSpotifyConnected = Boolean(authStatus?.authenticated)

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-zinc-800/80 bg-[#09090d]/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          {/* Brand */}
          <div className="flex items-center gap-3">
            <img
              src="/logo.png"
              alt="Artify Logo"
              className="h-9 w-9 rounded-xl border border-zinc-700/60 object-cover shadow-lg shadow-emerald-500/10"
            />
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold tracking-tight text-white">Artify</span>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
                  Studio
                </span>
              </div>
              <p className="hidden text-xs text-zinc-400 sm:block">
                Preserva y diseña arte musical
              </p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <nav className="order-3 flex w-full items-center gap-1 rounded-xl border border-zinc-800/80 bg-zinc-900/70 p-1 md:order-2 md:w-auto">
            {tabs.map((tab) => {
              const Icon = tab.icon
              const active = activeTab === tab.id
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => onTabChange(tab.id)}
                  className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition sm:text-sm md:flex-initial ${
                    active
                      ? 'bg-zinc-100 text-zinc-950 shadow-sm'
                      : 'text-zinc-400 hover:bg-zinc-800/70 hover:text-zinc-100'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{tab.label}</span>
                </button>
              )
            })}
          </nav>

          {/* Source & Spotify Controls */}
          <div className="order-2 flex items-center gap-2 md:order-3">
            {/* Source toggle */}
            <div className="flex items-center rounded-xl border border-zinc-800 bg-zinc-900/80 p-1 text-xs">
              <button
                type="button"
                onClick={() => onSourceChange('local')}
                title="Usar portadas guardadas en downloads/"
                className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-medium transition ${
                  resolvedSource === 'local' && source !== 'spotify'
                    ? 'bg-zinc-800 text-white'
                    : 'text-zinc-400 hover:text-zinc-200'
                }`}
              >
                <FolderOpen className="h-3.5 w-3.5" />
                <span>Local ({authStatus?.local_album_count ?? 0})</span>
              </button>
              <button
                type="button"
                disabled={!isSpotifyConnected}
                onClick={() => onSourceChange('spotify')}
                title={
                  isSpotifyConnected
                    ? 'Usar biblioteca en línea de Spotify'
                    : 'Conecta Spotify primero'
                }
                className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-medium transition ${
                  resolvedSource === 'spotify'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'text-zinc-400 hover:text-zinc-200 disabled:cursor-not-allowed disabled:opacity-40'
                }`}
              >
                <span className="h-2 w-2 rounded-full bg-emerald-400" />
                <span>Spotify</span>
              </button>
            </div>

            {isSpotifyConnected ? (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={onSync}
                  disabled={syncing}
                  title="Sincronizar todas las portadas de Spotify a downloads/"
                  className="flex items-center gap-1.5 rounded-xl border border-emerald-500/30 bg-emerald-500/15 px-3 py-2 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/25 disabled:opacity-50"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} />
                  <span className="hidden sm:inline">{syncing ? 'Sincronizando…' : 'Sincronizar'}</span>
                </button>
                <div className="hidden items-center gap-2 rounded-xl border border-zinc-800 bg-zinc-900/70 px-2.5 py-1.5 sm:flex">
                  {authStatus?.user?.avatar_url ? (
                    <img
                      src={authStatus.user.avatar_url}
                      alt={authStatus.user.display_name}
                      className="h-5 w-5 rounded-full object-cover"
                    />
                  ) : (
                    <div className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/25 text-[10px] font-bold text-emerald-300">
                      {authStatus?.user?.display_name?.slice(0, 1).toUpperCase() || 'S'}
                    </div>
                  )}
                  <span className="max-w-[100px] truncate text-xs text-zinc-200">
                    {authStatus?.user?.display_name}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={onLogout}
                  title="Desconectar Spotify"
                  className="rounded-xl border border-zinc-800 bg-zinc-900/70 p-2 text-zinc-400 transition hover:border-zinc-700 hover:text-white"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-1.5">
                <a
                  href="/api/auth/login"
                  className="flex items-center gap-2 rounded-xl bg-[#1DB954] px-3.5 py-2 text-xs font-semibold text-zinc-950 shadow-lg shadow-emerald-500/20 transition hover:bg-[#1ed760]"
                >
                  <span>Conectar Spotify</span>
                </a>
                <button
                  type="button"
                  onClick={() => setShowSetupHelp(true)}
                  title="Ver configuración de Redirect URI"
                  className="rounded-xl border border-zinc-800 bg-zinc-900/80 p-2 text-zinc-400 transition hover:text-white"
                >
                  <HelpCircle className="h-4 w-4" />
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Setup Help Modal */}
      {showSetupHelp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-2xl border border-zinc-800 bg-zinc-950 p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">
                Configuración de Spotify OAuth (Web)
              </h3>
              <button
                type="button"
                onClick={() => setShowSetupHelp(false)}
                className="rounded-lg p-1 text-zinc-400 hover:bg-zinc-800 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="space-y-3 text-sm text-zinc-300">
              <p>
                Para iniciar sesión con Spotify desde la web, asegúrate de registrar exactamente esta
                <strong> Redirect URI</strong> en tu{' '}
                <a
                  href="https://developer.spotify.com/dashboard"
                  target="_blank"
                  rel="noreferrer"
                  className="text-emerald-400 underline"
                >
                  Spotify Developer Dashboard
                </a>
                :
              </p>
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-3 font-mono text-xs text-emerald-300 select-all">
                {authStatus?.redirect_uri ?? 'http://127.0.0.1:8000/api/auth/callback'}
              </div>
              <p className="text-xs text-zinc-400">
                Mientras tanto, puedes explorar, filtrar por color, crear collages y diseñar pósters
                con tu <strong>Biblioteca Local</strong> ({authStatus?.local_album_count ?? 0}{' '}
                portadas detectadas en <code>downloads/</code>).
              </p>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
