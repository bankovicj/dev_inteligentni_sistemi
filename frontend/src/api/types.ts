// API types, mirrored 1:1 from the backend contract (version 0.3.1).
// JSON fields are snake_case; unknown values are null (fields are never omitted).

// ---- Enums ----

export type DamageClass = 'longitudinal_crack' | 'transverse_crack' | 'alligator_crack' | 'pothole'

/** Derived from DamageClass: pothole -> 'pothole', all crack classes -> 'crack'. */
export type DamageGroup = 'pothole' | 'crack'

/** low < 35, medium 35-65, high > 65 (severity_score). */
export type SeverityLevel = 'low' | 'medium' | 'high'

export type DamageStatus = 'new' | 'reported' | 'in_repair' | 'fixed' | 'rejected'

export type TripStatus = 'processing' | 'done' | 'failed'

/** From the OpenStreetMap `highway` tag. */
export type RoadType = 'primary' | 'secondary' | 'tertiary' | 'residential' | 'other' | 'unknown'

// ---- Shared value types ----

/** ISO 8601 UTC timestamp, e.g. "2026-12-05T10:00:00Z". */
export type IsoDateTime = string

/** [lat, lon] in WGS84 decimal degrees. */
export type LatLon = [number, number]

/** [x, y, w, h], normalized to 0-1 of the image size; (x, y) is the top-left corner. */
export type BBox = [number, number, number, number]

/** Error body returned by the API: {"detail": "Poruka na srpskom"}. */
export interface ApiErrorBody {
  detail: string
}

// ---- Trips ----

export interface TripOut {
  id: number
  name: string
  status: TripStatus
  /** Share of processed frames, 0-1. */
  progress: number
  created_at: IsoDateTime
  started_at: IsoDateTime
  duration_s: number | null
  distance_m: number | null
  frames_processed: number
  detections_count: number
  /** Detections confirmed by an accelerometer shock. */
  confirmed_count: number
  shocks_count: number
  new_damages_count: number
  auto_reported_count: number
  error: string | null
}

/** GET /api/trips/{id} */
export interface TripDetail extends TripOut {
  /** GPS points, thinned to at most 500. */
  route: LatLon[]
}

/** Multipart fields of POST /api/trips. */
export interface TripUpload {
  video: Blob
  telemetry: Blob
  name?: string
  video_offset_s?: number
}

// ---- Detections and damages ----

export interface DetectionOut {
  id: number
  trip_id: number
  damage_id: number
  /** Second in the video. */
  t: number
  seen_at: IsoDateTime
  lat: number
  lon: number
  damage_class: DamageClass
  confidence: number
  bbox: BBox
  area_ratio: number
  speed_mps: number
  confirmed: boolean
  shock_ms2: number | null
  image_url: string
}

export interface DamageOut {
  id: number
  lat: number
  lon: number
  damage_class: DamageClass
  status: DamageStatus
  /** 0-100 */
  severity_score: number
  severity_level: SeverityLevel
  /** 0-100 */
  priority_score: number
  detections_count: number
  trips_count: number
  confirmed: boolean
  max_confidence: number
  max_shock_ms2: number | null
  street: string | null
  district: string | null
  road_type: RoadType
  /** true if the system created the report by rule, false if a user requested it. */
  report_auto: boolean
  /** Consecutive trips (after the last detection) whose camera looked at the spot and did not see it. */
  missed_trips: number
  /** Active damage with enough misses: "probably fixed", the dispatcher confirms it. */
  fixed_suggested: boolean
  first_seen_at: IsoDateTime
  last_seen_at: IsoDateTime
  /** Relative URL, e.g. "/media/frames/88.jpg". */
  image_url: string | null
}

export interface DamageReport {
  text: string
  created_at: IsoDateTime
}

/** GET /api/damages/{id} */
export interface DamageDetail extends DamageOut {
  /** Sorted by seen_at. */
  detections: DetectionOut[]
  /** null until a report is generated. */
  report: DamageReport | null
}

export type DamageSort = 'priority' | 'severity' | 'last_seen'

/** Query parameters of GET /api/damages (all optional). */
export interface DamageQuery {
  /** Default on the backend: all except fixed and rejected. */
  status?: DamageStatus[]
  damage_class?: DamageClass[]
  min_severity?: number
  confirmed?: boolean
  district?: string
  /** true: only "probably fixed" damages */
  fixed_suggested?: boolean
  sort?: DamageSort
  limit?: number
}

/** Body of PATCH /api/damages/{id}. */
export interface DamageStatusUpdate {
  status: DamageStatus
}

/** POST /api/damages/{id}/report */
export interface ReportOut {
  damage_id: number
  text: string
  created_at: IsoDateTime
  auto: boolean
}

// ---- Misc ----

export interface HealthOut {
  status: 'ok'
  version: string
  detector: 'mock' | 'yolo'
  geocoder: 'none' | 'nominatim'
  auto_report: boolean
}

export interface TopStreet {
  street: string
  district: string | null
  count: number
  avg_severity: number
}

export interface StatsOut {
  trips_total: number
  damages_total: number
  by_class: Record<DamageClass, number>
  by_severity: Record<SeverityLevel, number>
  by_status: Record<DamageStatus, number>
  top_streets: TopStreet[]
}

export interface ImageDetection {
  damage_class: DamageClass
  confidence: number
  bbox: BBox
}

/** POST /api/detect */
export interface DetectOut {
  width: number
  height: number
  detections: ImageDetection[]
  inference_ms: number
}

// ---- Telemetry (upload input, version 1) ----

export interface TelemetryGps {
  /** Seconds from the start of the video. */
  t: number
  lat: number
  lon: number
  /** Optional; the backend computes it from positions when missing. */
  speed_mps?: number
  accuracy_m?: number
}

/** m/s², including gravity. */
export interface TelemetryAccel {
  t: number
  x: number
  y: number
  z: number
}

export interface Telemetry {
  version: 1
  source?: 'phone' | 'simulator'
  started_at: IsoDateTime
  /** ~1 Hz, at least 2 points. */
  gps: TelemetryGps[]
  /** ~50 Hz; without it no detection can be confirmed by a shock. */
  accel?: TelemetryAccel[]
}
