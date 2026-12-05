import type { DamageClass, DamageQuery, DamageSort, DamageStatus } from '../api/types'
import { DAMAGE_CLASS_LABEL, DAMAGE_STATUS_LABEL, capitalize } from '../labels'

/** Filter state of the map page; `toQuery` turns it into API query parameters. */
export interface MapFilters {
  damageClass: 'all' | 'cracks' | DamageClass
  minSeverity: number
  status: 'active' | 'all' | DamageStatus
  confirmedOnly: boolean
  /** '' = all districts */
  district: string
  fixedSuggestedOnly: boolean
  sort: DamageSort
}

export const DEFAULT_FILTERS: MapFilters = {
  damageClass: 'all',
  minSeverity: 0,
  status: 'active',
  confirmedOnly: false,
  district: '',
  fixedSuggestedOnly: false,
  sort: 'priority',
}

const CRACK_CLASSES: DamageClass[] = ['longitudinal_crack', 'transverse_crack', 'alligator_crack']
const ALL_STATUSES: DamageStatus[] = ['new', 'reported', 'in_repair', 'fixed', 'rejected']

export function toQuery(filters: MapFilters): DamageQuery {
  const query: DamageQuery = {}
  if (filters.damageClass === 'cracks') query.damage_class = CRACK_CLASSES
  else if (filters.damageClass !== 'all') query.damage_class = [filters.damageClass]
  if (filters.minSeverity > 0) query.min_severity = filters.minSeverity
  // 'active' is the backend default (everything except fixed and rejected).
  if (filters.status === 'all') query.status = ALL_STATUSES
  else if (filters.status !== 'active') query.status = [filters.status]
  if (filters.confirmedOnly) query.confirmed = true
  if (filters.district) query.district = filters.district
  if (filters.fixedSuggestedOnly) query.fixed_suggested = true
  // 'priority' is the backend default.
  if (filters.sort !== 'priority') query.sort = filters.sort
  return query
}

/** How many filters differ from the defaults (shown on the mobile filter button). */
export function activeFilterCount(filters: MapFilters): number {
  return (Object.keys(DEFAULT_FILTERS) as (keyof MapFilters)[]).filter((k) => filters[k] !== DEFAULT_FILTERS[k])
    .length
}

interface Props {
  value: MapFilters
  onChange: (value: MapFilters) => void
  /** Districts that have at least one damage (from reverse geocoding). */
  districts: string[]
  /** On narrow screens the filters are folded away unless open. */
  open: boolean
}

export default function Filters({ value, onChange, districts, open }: Props) {
  const set = <K extends keyof MapFilters>(key: K, v: MapFilters[K]) => onChange({ ...value, [key]: v })

  return (
    <div className={open ? 'filters open' : 'filters'}>
      <label>
        Vrsta
        <select
          value={value.damageClass}
          onChange={(e) => set('damageClass', e.target.value as MapFilters['damageClass'])}
        >
          <option value="all">Sve vrste</option>
          <option value="pothole">Udarne rupe</option>
          <option value="cracks">Sve pukotine</option>
          {CRACK_CLASSES.map((c) => (
            <option key={c} value={c}>
              {capitalize(DAMAGE_CLASS_LABEL[c])}
            </option>
          ))}
        </select>
      </label>
      <label>
        Ozbiljnost
        <select value={value.minSeverity} onChange={(e) => set('minSeverity', Number(e.target.value))}>
          <option value={0}>Sve</option>
          <option value={35}>Srednja i visoka (35+)</option>
          <option value={65}>Visoka (65+)</option>
        </select>
      </label>
      <label>
        Status
        <select value={value.status} onChange={(e) => set('status', e.target.value as MapFilters['status'])}>
          <option value="active">Aktivna (bez popravljenih i odbačenih)</option>
          <option value="all">Svi statusi</option>
          {ALL_STATUSES.map((s) => (
            <option key={s} value={s}>
              {capitalize(DAMAGE_STATUS_LABEL[s])}
            </option>
          ))}
        </select>
      </label>
      <label>
        Opština
        <select value={value.district} onChange={(e) => set('district', e.target.value)}>
          <option value="">Sve opštine</option>
          {districts.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Redosled liste
        <select value={value.sort} onChange={(e) => set('sort', e.target.value as DamageSort)}>
          <option value="priority">Po prioritetu popravke</option>
          <option value="severity">Po ozbiljnosti</option>
          <option value="last_seen">Najskorije viđena</option>
        </select>
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={value.confirmedOnly}
          onChange={(e) => set('confirmedOnly', e.target.checked)}
        />
        Samo potvrđena udarom
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={value.fixedSuggestedOnly}
          onChange={(e) => set('fixedSuggestedOnly', e.target.checked)}
        />
        Samo verovatno popravljena
      </label>
    </div>
  )
}
