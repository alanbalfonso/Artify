import type { AuthStatus } from '../types'
import { requestJson } from './client'

export async function fetchAuthStatus(signal?: AbortSignal): Promise<AuthStatus> {
  return requestJson<AuthStatus>('/api/auth/status', { signal })
}

export async function logoutSpotify(): Promise<void> {
  await requestJson<{ ok: boolean }>('/api/auth/logout', { method: 'POST' })
}
