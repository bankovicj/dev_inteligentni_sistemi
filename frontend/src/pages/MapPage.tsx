import { useState } from 'react'
import { getDamages, getStats } from '../api/client'
import type { DamageOut, DamageStatus } from '../api/types'
import BaseMap from '../components/BaseMap'
import DamageList from '../components/DamageList'
import DamageMarker from '../components/DamageMarker'
import Filters, { DEFAULT_FILTERS, toQuery, type MapFilters } from '../components/Filters'
import FlyTo from '../components/FlyTo'
import SeverityLegend from '../components/SeverityLegend'
import StatsCards from '../components/StatsCards'
import { useFetch } from '../hooks/useFetch'

const ALL_STATUSES: DamageStatus[] = ['new', 'reported', 'in_repair', 'fixed', 'rejected']

/** Distinct district names of all damages, for the district filter. */
async function loadDistricts(): Promise<string[]> {
  const all = await getDamages({ status: ALL_STATUSES, limit: 5000 })
  const names = new Set(all.map((d) => d.district).filter((name): name is string => !!name))
  return [...names].sort((a, b) => a.localeCompare(b, 'sr-Latn'))
}

export default function MapPage() {
  const [filters, setFilters] = useState<MapFilters>(DEFAULT_FILTERS)
  const [selected, setSelected] = useState<DamageOut | null>(null)
  const query = toQuery(filters)
  const damages = useFetch(() => getDamages(query), [JSON.stringify(query)])
  const stats = useFetch(getStats, [])
  const districts = useFetch(loadDistricts, [])

  const list = damages.data ?? []

  return (
    <div className="map-page">
      <aside className="map-sidebar">
        {stats.data && <StatsCards stats={stats.data} />}
        <Filters value={filters} onChange={setFilters} districts={districts.data ?? []} />
        <h2>
          Prioriteti{damages.data && ` (${list.length})`}
          {damages.loading && <span className="muted small"> učitavanje…</span>}
        </h2>
        {damages.error && <p className="error">{damages.error}</p>}
        {damages.data && list.length === 0 && (
          <p className="muted">Nema oštećenja za izabrane filtere.</p>
        )}
        <DamageList damages={list} selectedId={selected?.id ?? null} onSelect={setSelected} />
      </aside>
      <div className="map-area">
        <BaseMap>
          {list.map((d) => (
            <DamageMarker key={d.id} damage={d} selected={d.id === selected?.id} onSelect={setSelected} />
          ))}
          <FlyTo target={selected ? [selected.lat, selected.lon] : null} />
        </BaseMap>
        <SeverityLegend />
      </div>
    </div>
  )
}
