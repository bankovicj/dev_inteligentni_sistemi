// Serbian (Latin) labels and colors for API enum values.
import type { DamageClass, DamageGroup, DamageStatus, RoadType, SeverityLevel, TripStatus } from './api/types'

export const DAMAGE_CLASS_LABEL: Record<DamageClass, string> = {
  pothole: 'udarna rupa',
  longitudinal_crack: 'uzdužna pukotina',
  transverse_crack: 'poprečna pukotina',
  alligator_crack: 'mrežasta pukotina',
}

export const DAMAGE_GROUP_LABEL: Record<DamageGroup, string> = {
  pothole: 'rupa',
  crack: 'pukotina',
}

/** Pothole and crack detections get different colors on maps and images. */
export const DAMAGE_GROUP_COLOR: Record<DamageGroup, string> = {
  pothole: '#6a1b9a',
  crack: '#1565c0',
}

export const SEVERITY_LABEL: Record<SeverityLevel, string> = {
  low: 'niska',
  medium: 'srednja',
  high: 'visoka',
}

export const SEVERITY_COLOR: Record<SeverityLevel, string> = {
  low: '#2e7d32',
  medium: '#ef6c00',
  high: '#c62828',
}

export const DAMAGE_STATUS_LABEL: Record<DamageStatus, string> = {
  new: 'novo',
  reported: 'prijavljeno',
  in_repair: 'u popravci',
  fixed: 'popravljeno',
  rejected: 'odbačeno',
}

export const DAMAGE_STATUS_COLOR: Record<DamageStatus, string> = {
  new: '#52606d',
  reported: '#1565c0',
  in_repair: '#6a1b9a',
  fixed: '#2e7d32',
  rejected: '#9aa5b1',
}

/** Ring around map markers of damages that are already reported (same color as the status badge). */
export const REPORTED_RING_COLOR = DAMAGE_STATUS_COLOR.reported

/** Marker and badge of a damage that recent trips passed without seeing it. */
export const FIXED_SUGGESTED_LABEL = 'verovatno popravljeno'
export const FIXED_SUGGESTED_COLOR = DAMAGE_STATUS_COLOR.fixed

export const TRIP_STATUS_LABEL: Record<TripStatus, string> = {
  processing: 'u obradi',
  done: 'obrađeno',
  failed: 'greška',
}

export const ROAD_TYPE_LABEL: Record<RoadType, string> = {
  primary: 'primarni put',
  secondary: 'sekundarni put',
  tertiary: 'tercijarni put',
  residential: 'stambena ulica',
  other: 'ostalo',
  unknown: 'nepoznato',
}

export function damageGroup(damageClass: DamageClass): DamageGroup {
  return damageClass === 'pothole' ? 'pothole' : 'crack'
}

export function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}
