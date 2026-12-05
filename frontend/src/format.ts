// Number and date formatting for the UI (Serbian conventions: decimal comma, dd.mm.yyyy.).

const pad = (n: number) => String(n).padStart(2, '0')

export function formatNumber(value: number, fractionDigits = 0): string {
  return value.toLocaleString('sr-Latn-RS', {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  })
}

export function formatDate(iso: string): string {
  const d = new Date(iso)
  return `${pad(d.getDate())}.${pad(d.getMonth() + 1)}.${d.getFullYear()}.`
}

export function formatDateTime(iso: string): string {
  const d = new Date(iso)
  return `${formatDate(iso)} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/** 124.5 -> "2:04" (rounded down, like a stopwatch) */
export function formatClock(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds))
  return `${Math.floor(total / 60)}:${pad(total % 60)}`
}

/** 124.5 -> "2:04 min" */
export function formatDuration(seconds: number | null): string {
  return seconds === null ? '–' : `${formatClock(seconds)} min`
}

/** 830 -> "830 m", 1830.2 -> "1,8 km" */
export function formatDistance(meters: number | null): string {
  if (meters === null) return '–'
  return meters < 1000 ? `${formatNumber(meters)} m` : `${formatNumber(meters / 1000, 1)} km`
}

export function formatFileSize(bytes: number): string {
  return bytes < 1024 * 1024 ? `${formatNumber(bytes / 1024)} KB` : `${formatNumber(bytes / 1024 / 1024, 1)} MB`
}

export function formatPercent(fraction: number): string {
  return `${Math.round(fraction * 100)} %`
}

/**
 * Serbian plural form: 1 vožnja, 2-4 vožnje, 5+ vožnji (11-14 take the last form).
 * plural(3, 'novo oštećenje', 'nova oštećenja', 'novih oštećenja') -> "3 nova oštećenja"
 */
export function plural(n: number, one: string, few: string, many: string): string {
  const lastTwo = n % 100
  const last = n % 10
  const word = lastTwo >= 11 && lastTwo <= 14 ? many : last === 1 ? one : last >= 2 && last <= 4 ? few : many
  return `${n} ${word}`
}
