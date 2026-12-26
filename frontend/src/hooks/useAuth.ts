import { useCallback, useEffect, useState } from 'react'
import { fetchAuthStatus, logoutSpotify } from '../api'
import type { AuthStatus, LibrarySource } from '../types'

interface InitialOAuthState {
  initialSource: LibrarySource
  initialError: string | null
  hasOAuthParams: boolean
}

function readInitialOAuthState(): InitialOAuthState {
  if (typeof window === 'undefined') {
    return { initialSource: 'auto', initialError: null, hasOAuthParams: false }
  }
  const params = new URLSearchParams(window.location.search)
  if (params.get('connected') === '1') {
    return { initialSource: 'spotify', initialError: null, hasOAuthParams: true }
  }
  const authError = params.get('auth_error')
  if (authError) {
    return {
      initialSource: 'auto',
      initialError: `No se pudo iniciar sesión en Spotify (${authError}). Puedes seguir usando tu Biblioteca Local.`,
      hasOAuthParams: true,
    }
  }
  return { initialSource: 'auto', initialError: null, hasOAuthParams: false }
}

export function useAuth() {
  const [oauthState] = useState<InitialOAuthState>(readInitialOAuthState)
  const [authStatus, setAuthStatus] = useState<AuthStatus | null>(null)
  const [authError, setAuthError] = useState<string | null>(oauthState.initialError)

  const refreshStatus = useCallback(async (signal?: AbortSignal) => {
    try {
      const status = await fetchAuthStatus(signal)
      setAuthStatus(status)
    } catch {
      // Ignore transient initial status failure
    }
  }, [])

  useEffect(() => {
    if (oauthState.hasOAuthParams) {
      const cleanUrl = `${window.location.pathname}${window.location.hash}`
      window.history.replaceState({}, '', cleanUrl)
    }
    const controller = new AbortController()
    const timer = setTimeout(() => {
      void refreshStatus(controller.signal)
    }, 0)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [oauthState.hasOAuthParams, refreshStatus])

  const logout = useCallback(async () => {
    await logoutSpotify()
    await refreshStatus()
  }, [refreshStatus])

  const clearAuthError = useCallback(() => setAuthError(null), [])

  return {
    authStatus,
    initialSource: oauthState.initialSource,
    authError,
    clearAuthError,
    refreshStatus,
    logout,
  }
}
