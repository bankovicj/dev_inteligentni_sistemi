import { useEffect, useRef } from 'react'
import type { CircleMarker as LeafletCircleMarker } from 'leaflet'
import { CircleMarker, Popup } from 'react-leaflet'
import { Link } from 'react-router'
import type { DamageOut } from '../api/types'
import { formatNumber, plural } from '../format'
import { DAMAGE_CLASS_LABEL, FIXED_SUGGESTED_COLOR, REPORTED_RING_COLOR, SEVERITY_COLOR, capitalize } from '../labels'
import FixedSuggestedBadge from './FixedSuggestedBadge'
import SeverityBadge from './SeverityBadge'
import StatusBadge from './StatusBadge'

interface Props {
  damage: DamageOut
  selected: boolean
  onSelect: (damage: DamageOut) => void
}

export default function DamageMarker({ damage, selected, onSelect }: Props) {
  const ref = useRef<LeafletCircleMarker>(null)
  const reported = damage.status === 'reported'

  useEffect(() => {
    if (selected) ref.current?.openPopup()
  }, [selected])

  return (
    <CircleMarker
      ref={ref}
      center={[damage.lat, damage.lon]}
      radius={selected ? 11 : 8}
      // Reported damages get a dark ring: the authority already has them.
      // "Probably fixed" fades out with a dashed green edge.
      pathOptions={{
        color: damage.fixed_suggested ? FIXED_SUGGESTED_COLOR : reported ? REPORTED_RING_COLOR : '#ffffff',
        weight: reported || damage.fixed_suggested ? 4 : 2,
        dashArray: damage.fixed_suggested ? '4 4' : undefined,
        fillColor: SEVERITY_COLOR[damage.severity_level],
        fillOpacity: damage.fixed_suggested ? 0.4 : 0.9,
      }}
      eventHandlers={{ click: () => onSelect(damage) }}
    >
      <Popup>
        <div className="popup">
          <strong>{capitalize(DAMAGE_CLASS_LABEL[damage.damage_class])}</strong>
          <div className="popup-badges">
            <SeverityBadge level={damage.severity_level} score={damage.severity_score} />
            <StatusBadge status={damage.status} />
            {reported && damage.report_auto && <span className="badge report-auto">automatski</span>}
            {damage.fixed_suggested && <FixedSuggestedBadge />}
          </div>
          <div>
            {damage.street ?? 'Nepoznata ulica'}
            {damage.district && `, ${damage.district}`}
          </div>
          <div className="muted">
            Prioritet {formatNumber(damage.priority_score)} ·{' '}
            {plural(damage.trips_count, 'vožnja', 'vožnje', 'vožnji')} ·{' '}
            {damage.confirmed ? 'potvrđeno udarom' : 'bez potvrde udarom'}
          </div>
          <Link to={`/damages/${damage.id}`}>Detalj →</Link>
        </div>
      </Popup>
    </CircleMarker>
  )
}
