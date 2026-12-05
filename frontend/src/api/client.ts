// The only place that talks to the backend. All paths are relative (/api/...),
// so the dev server proxy forwards them to the backend.
import type {
  ApiErrorBody,
  DamageOut,
  DamageQuery,
  StatsOut,
} from './types'

/** Error with a message that can be shown to the user (in Serbian). */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function messageFromBody(status: number, body: unknown): string {
  const detail = (body as Partial<ApiErrorBody> | null)?.detail
  if (typeof detail === 'string') return detail
  if (status === 404) return 'Traženi podatak ne postoji.'
  if (status === 422) return 'Neispravan zahtev.'
  return `Greška na serveru (${status}).`
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new ApiError(0, 'Server nije dostupan. Proveri da li backend radi.')
  }
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(response.status, messageFromBody(response.status, body))
  return body as T
}

function queryString(params: Record<string, string | number | boolean | string[] | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined) continue
    if (Array.isArray(value)) {
      if (value.length > 0) search.set(key, value.join(','))
    } else {
      search.set(key, String(value))
    }
  }
  const text = search.toString()
  return text ? `?${text}` : ''
}

// ---- Damages ----

export function getDamages(query: DamageQuery = {}): Promise<DamageOut[]> {
  return request(`/api/damages${queryString({ ...query })}`)
}

// ---- Misc ----

export function getStats(): Promise<StatsOut> {
  return request('/api/stats')
}
