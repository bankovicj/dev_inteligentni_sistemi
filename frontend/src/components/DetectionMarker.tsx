import { CircleMarker, Popup } from 'react-leaflet'
import { Link } from 'react-router'
import type { DetectionOut } from '../api/types'
import { formatNumber, formatPercent } from '../format'
import { DAMAGE_CLASS_LABEL, capitalize, damageGroup } from '../labels'

/** Pothole and crack detections get different colors; confirmed ones are filled. */
export const GROUP_COLOR = { pothole: '#6a1b9a', crack: '#1565c0' } as const

export default function DetectionMarker({ detection }: { detection: DetectionOut }) {
  const color = GROUP_COLOR[damageGroup(detection.damage_class)]
  return (
    <CircleMarker
      center={[detection.lat, detection.lon]}
      radius={7}
      pathOptions={{
        color,
        weight: 2,
        fillColor: detection.confirmed ? color : '#ffffff',
        fillOpacity: 0.9,
        dashArray: detection.confirmed ? undefined : '3 3',
      }}
    >
      <Popup>
        <div className="popup">
          <strong>{capitalize(DAMAGE_CLASS_LABEL[detection.damage_class])}</strong>
          <div>
            {formatNumber(detection.t, 1)} s u videu · pouzdanost {formatPercent(detection.confidence)}
          </div>
          <div className="muted">
            {detection.confirmed && detection.shock_ms2 !== null
              ? `Potvrđeno udarom ${formatNumber(detection.shock_ms2, 1)} m/s²`
              : 'Bez potvrde udarom'}
          </div>
          <Link to={`/damages/${detection.damage_id}`}>Oštećenje #{detection.damage_id} →</Link>
        </div>
      </Popup>
    </CircleMarker>
  )
}
