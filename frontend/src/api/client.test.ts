import { afterEach, describe, expect, it, vi } from 'vitest'
import { isAbortError, parseApiError, requestJson } from './client'

describe('api client', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('parses string and pydantic array error details', async () => {
    const strRes = new Response(JSON.stringify({ detail: 'No autorizado' }), { status: 401 })
    expect(await parseApiError(strRes)).toBe('No autorizado')

    const valRes = new Response(
      JSON.stringify({ detail: [{ msg: 'Field required' }, { msg: 'Too long' }] }),
      { status: 422 }
    )
    expect(await parseApiError(valRes)).toBe('Field required · Too long')

    const emptyRes = new Response('not-json', { status: 500 })
    expect(await parseApiError(emptyRes)).toBe('Error HTTP 500')
  })

  it('forwards AbortSignal to fetch and identifies AbortError', async () => {
    const controller = new AbortController()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), { status: 200 })
    )

    const result = await requestJson<{ status: string }>('/api/health', {
      signal: controller.signal,
    })

    expect(result).toEqual({ status: 'ok' })
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/health',
      expect.objectContaining({
        credentials: 'include',
        signal: controller.signal,
      })
    )
    expect(isAbortError(new DOMException('aborted', 'AbortError'))).toBe(true)
    expect(isAbortError(new Error('other'))).toBe(false)
  })
})
