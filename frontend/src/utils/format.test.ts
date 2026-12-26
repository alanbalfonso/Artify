import { describe, expect, it } from 'vitest'
import {
  computeProgressTimestamp,
  formatDurationMs,
  parseDurationSeconds,
  sanitizeDownloadFilename,
} from './format'

describe('format utils', () => {
  it('formats duration milliseconds safely', () => {
    expect(formatDurationMs(183000)).toBe('3:03')
    expect(formatDurationMs(null, '3:30')).toBe('3:30')
    expect(formatDurationMs(0)).toBe('')
  })

  it('parses valid M:SS labels', () => {
    expect(parseDurationSeconds('3:07')).toBe(187)
    expect(parseDurationSeconds('0:00')).toBeUndefined()
    expect(parseDurationSeconds('3:65')).toBeUndefined()
    expect(parseDurationSeconds('invalid')).toBeUndefined()
  })

  it('computes deterministic progress timestamps', () => {
    expect(computeProgressTimestamp(200000)).toBe('1:16')
    expect(computeProgressTimestamp(null)).toBe('1:18')
  })

  it('sanitizes download filenames', () => {
    expect(sanitizeDownloadFilename('Album: One / Two?')).toBe('Album One  Two')
    expect(sanitizeDownloadFilename('***', 'fallback')).toBe('fallback')
  })
})
