export function formatDurationMs(ms?: number | null, fallback = ''): string {
  if (!ms || ms <= 0) return fallback
  const totalSec = Math.floor(ms / 1000)
  const mins = Math.floor(totalSec / 60)
  const secs = totalSec % 60
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

export function parseDurationSeconds(label: string): number | undefined {
  const match = label.trim().match(/^(\d+):([0-5]\d)$/)
  if (!match) return undefined
  const total = Number(match[1]) * 60 + Number(match[2])
  return total > 0 ? total : undefined
}

export function computeProgressTimestamp(ms?: number | null): string {
  if (!ms || ms <= 0) return '1:18'
  const curSec = Math.max(1, Math.floor((ms / 1000) * 0.38))
  const mins = Math.floor(curSec / 60)
  const secs = curSec % 60
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

export function sanitizeDownloadFilename(raw: string, fallback = 'artify'): string {
  const cleaned = raw.replace(/[^a-zA-Z0-9-_ ]/g, '').trim()
  return cleaned || fallback
}
