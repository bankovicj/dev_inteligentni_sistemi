import { useState } from 'react'
import { Link } from 'react-router'
import { getDamages, getStats } from '../api/client'
import type { DamageOut, DamageStatus, TopStreet } from '../api/types'
import BaseMap from '../components/BaseMap'
import DamageList from '../components/DamageList'
import DamageMarker from '../components/DamageMarker'
import Filters, { DEFAULT_FILTERS, activeFilterCount, toQuery, type MapFilters } from '../components/Filters'
import FlyTo from '../components/FlyTo'
import SeverityLegend from '../components/SeverityLegend'
import StateMessage, { LoadError } from '../components/StateMessage'
import StatsCards from '../components/StatsCards'
import TopStreets from '../components/TopStreets'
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
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [selected, setSelected] = useState<DamageOut | null>(null)
  const query = toQuery(filters)
  const damages = useFetch(() => getDamages(query), [JSON.stringify(query)])
  const stats = useFetch(getStats, [])
  const districts = useFetch(loadDistricts, [])

  const list = damages.data ?? []
  const activeFilters = activeFilterCount(filters)
  const noDamagesAtAll = stats.data?.damages_total === 0

  /** Selects the most urgent listed damage on that street (the API has no street filter). */
  function selectStreet(street: TopStreet) {
    const match = list.find((d) => d.street === street.street && d.district === street.district)
    if (match) setSelected(match)
  }

  function retry() {
    damages.reload()
    stats.reload()
    districts.reload()
  }

  return (
    <div className="map-page">
      <aside className="map-sidebar">
        {stats.data && <StatsCards stats={stats.data} />}
        {stats.data && <TopStreets streets={stats.data.top_streets} onSelect={selectStreet} />}
        <button type="button" className="filters-toggle" onClick={() => setFiltersOpen(!filtersOpen)}>
          {filtersOpen ? 'Sakrij filtere' : 'Filteri'}
          {activeFilters > 0 && ` (${activeFilters})`}
        </button>
        <Filters value={filters} onChange={setFilters} districts={districts.data ?? []} open={filtersOpen} />
        <h2>
          {filters.sort === 'priority' ? 'Prioriteti' : 'Oštećenja'}
          {damages.data && ` (${list.length})`}
          {damages.loading && <span className="muted small"> učitavanje…</span>}
        </h2>
        {damages.error && (
          <LoadError what="Oštećenja" error={damages.error} status={damages.errorStatus} onRetry={retry} />
        )}
        {damages.data && list.length === 0 && !damages.error &&
          (noDamagesAtAll ? (
            <StateMessage
              title="Još nema oštećenja"
              actions={
                <>
                  <Link to="/trips" className="button">
                    Otpremi vožnju
                  </Link>
                  <Link to="/record" className="button secondary">
                    Snimi telefonom
                  </Link>
                </>
              }
            >
              Oštećenja se pojave na mapi kad se obradi prva vožnja.
            </StateMessage>
          ) : (
            <StateMessage
              title="Nema oštećenja za izabrane filtere"
              actions={
                activeFilters > 0 && (
                  <button type="button" className="button secondary" onClick={() => setFilters(DEFAULT_FILTERS)}>
                    Poništi filtere
                  </button>
                )
              }
            />
          ))}
        <DamageList damages={list} selectedId={selected?.id ?? null} onSelect={setSelected} sort={filters.sort} />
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
