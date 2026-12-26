import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useBlobPreview } from './useBlobPreview'

describe('useBlobPreview', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('debounces requests, revokes previous ObjectURL, and aborts stale requests', async () => {
    let counter = 0
    const createSpy = vi
      .spyOn(URL, 'createObjectURL')
      .mockImplementation(() => `blob:preview-${++counter}`)
    const revokeSpy = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})

    const signals: AbortSignal[] = []
    const fetcher = vi.fn(async (_params: { id: number }, signal: AbortSignal) => {
      signals.push(signal)
      return new Blob(['img'], { type: 'image/png' })
    })

    const { result, rerender, unmount } = renderHook(
      ({ id }) => useBlobPreview({ id }, true, fetcher, 200),
      { initialProps: { id: 1 } }
    )

    // Change rapidly before debounce finishes -> only id:2 should execute
    rerender({ id: 2 })
    await act(async () => {
      vi.advanceTimersByTime(200)
      await Promise.resolve()
    })

    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith({ id: 2 }, expect.any(AbortSignal))
    expect(result.current.previewUrl).toBe('blob:preview-1')

    // Next update revokes previous URL
    rerender({ id: 3 })
    await act(async () => {
      vi.advanceTimersByTime(200)
      await Promise.resolve()
    })

    expect(createSpy).toHaveBeenCalledTimes(2)
    expect(revokeSpy).toHaveBeenCalledWith('blob:preview-1')
    expect(result.current.previewUrl).toBe('blob:preview-2')

    // Unmount aborts and revokes latest URL
    unmount()
    expect(signals[1].aborted).toBe(true)
    expect(revokeSpy).toHaveBeenCalledWith('blob:preview-2')
  })
})
