// The only place that talks to the backend. All paths are relative (/api/...),
// so the dev server proxy forwards them to the backend.
import type {
  ApiErrorBody,
  DamageDetail,
  DamageOut,
  DamageQuery,
  DamageStatus,
  DetectionOut,
  DetectOut,
  HealthOut,
  ReportOut,
  StatsOut,
  TripDetail,
  TripOut,
  TripUpload,
} from './types'

/** Error with a message that can be shown to the user (in Serbian). */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

const NETWORK_ERROR = 'Server nije dostupan. Proveri da li backend radi.'

function messageFromBody(status: number, body: unknown): string {
  const detail = (body as Partial<ApiErrorBody> | null)?.detail
  if (typeof detail === 'string') return detail
  // The dev server proxy answers 502-504 when the backend is not running.
  if (status >= 502 && status <= 504) return NETWORK_ERROR
  if (status === 404) return 'Traženi podatak ne postoji.'
  if (status === 413) return 'Fajl je prevelik.'
  if (status === 422) return 'Neispravan zahtev.'
  return `Greška na serveru (${status}).`
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new ApiError(0, NETWORK_ERROR)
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

export function getDamage(id: number | string): Promise<DamageDetail> {
  return request(`/api/damages/${id}`)
}

export function updateDamageStatus(id: number, status: DamageStatus): Promise<DamageOut> {
  return request(`/api/damages/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  })
}

/** Generates (or regenerates) the report by the template; a new damage becomes reported. */
export function createReport(id: number): Promise<ReportOut> {
  return request(`/api/damages/${id}/report`, { method: 'POST' })
}

// ---- Trips ----

export function getTrips(): Promise<TripOut[]> {
  return request('/api/trips')
}

export function getTrip(id: number | string): Promise<TripDetail> {
  return request(`/api/trips/${id}`)
}

export function getTripDetections(id: number | string): Promise<DetectionOut[]> {
  return request(`/api/trips/${id}/detections`)
}

function videoFileName(video: Blob): string {
  if (video instanceof File) return video.name
  return video.type.includes('mp4') ? 'video.mp4' : 'video.webm'
}

/**
 * Uploads a trip (video + telemetry) and starts processing on the server.
 * Uses XMLHttpRequest instead of fetch because only it reports upload progress.
 */
export function uploadTrip(upload: TripUpload, onProgress?: (fraction: number) => void): Promise<TripOut> {
  const form = new FormData()
  form.append('video', upload.video, videoFileName(upload.video))
  form.append('telemetry', upload.telemetry, 'telemetry.json')
  if (upload.name) form.append('name', upload.name)
  if (upload.video_offset_s) form.append('video_offset_s', String(upload.video_offset_s))

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/trips')
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress?.(e.loaded / e.total)
    }
    xhr.onload = () => {
      let body: unknown = null
      try {
        body = JSON.parse(xhr.responseText)
      } catch {
        // Non-JSON body: handled below by the status code.
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body as TripOut)
      else reject(new ApiError(xhr.status, messageFromBody(xhr.status, body)))
    }
    xhr.onerror = () => reject(new ApiError(0, NETWORK_ERROR))
    xhr.send(form)
  })
}

// ---- Misc ----

export function getHealth(): Promise<HealthOut> {
  return request('/api/health')
}

export function getStats(): Promise<StatsOut> {
  return request('/api/stats')
}

/** Runs the detector on one image; nothing is saved on the server. */
export function detectImage(image: File): Promise<DetectOut> {
  const form = new FormData()
  form.append('image', image, image.name)
  return request('/api/detect', { method: 'POST', body: form })
}
