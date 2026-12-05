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
