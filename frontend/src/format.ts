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

/** 124.5 -> "2:05 min" */
export function formatDuration(seconds: number | null): string {
  if (seconds === null) return '–'
  const total = Math.round(seconds)
  return `${Math.floor(total / 60)}:${pad(total % 60)} min`
}

/** 830 -> "830 m", 1830.2 -> "1,8 km" */
export function formatDistance(meters: number | null): string {
  if (meters === null) return '–'
  return meters < 1000 ? `${formatNumber(meters)} m` : `${formatNumber(meters / 1000, 1)} km`
}

export function formatPercent(fraction: number): string {
  return `${Math.round(fraction * 100)} %`
}
