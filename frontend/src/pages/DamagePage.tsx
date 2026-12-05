import { useState } from 'react'
import { CircleMarker } from 'react-leaflet'
import { Link, useParams } from 'react-router'
import { getDamage, updateDamageStatus } from '../api/client'
import type { DamageStatus, ReportOut } from '../api/types'
import BaseMap from '../components/BaseMap'
import BBoxImage from '../components/BBoxImage'
import FixedSuggestedBadge from '../components/FixedSuggestedBadge'
import ReportCard from '../components/ReportCard'
import SeverityBadge from '../components/SeverityBadge'
import { LoadError } from '../components/StateMessage'
import StatusBadge from '../components/StatusBadge'
import { formatDate, formatDateTime, formatNumber, formatPercent, plural } from '../format'
import { useFetch } from '../hooks/useFetch'
import {
  DAMAGE_CLASS_LABEL,
  DAMAGE_STATUS_LABEL,
  ROAD_TYPE_LABEL,
  SEVERITY_COLOR,
  capitalize,
} from '../labels'

const STATUSES: DamageStatus[] = ['new', 'reported', 'in_repair', 'fixed', 'rejected']

export default function DamagePage() {
  const { id = '' } = useParams()
  const damage = useFetch(() => getDamage(id), [id])
  const [saving, setSaving] = useState(false)
  const [statusError, setStatusError] = useState<string | null>(null)

  if (damage.error && !damage.data) {
    return (
      <section className="page">
        <LoadError
          what={`Oštećenje #${id}`}
          error={damage.error}
          status={damage.errorStatus}
          onRetry={damage.reload}
          back={{ to: '/', label: 'Nazad na mapu' }}
        />
      </section>
    )
  }
  if (!damage.data) return <section className="page muted">Učitavanje…</section>

  const d = damage.data

  async function changeStatus(status: DamageStatus) {
    setSaving(true)
    setStatusError(null)
    try {
      const updated = await updateDamageStatus(d.id, status)
      damage.setData({ ...d, ...updated })
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : 'Promena statusa nije uspela.')
    } finally {
      setSaving(false)
    }
  }

  function onReport(report: ReportOut) {
    damage.setData({
      ...d,
      report: { text: report.text, created_at: report.created_at },
      report_auto: report.auto,
      // A manual report moves a new damage to reported; other statuses stay.
      status: d.status === 'new' ? 'reported' : d.status,
    })
  }

  const facts: [string, string][] = [
    ['Ulica', d.street ?? 'nepoznata'],
    ['Opština', d.district ?? 'nepoznata'],
    ['Tip puta', ROAD_TYPE_LABEL[d.road_type]],
    ['Prioritet popravke', `${formatNumber(d.priority_score)} / 100`],
    ['Detekcije', `${plural(d.detections_count, 'detekcija', 'detekcije', 'detekcija')} u ${plural(d.trips_count, 'vožnji', 'vožnje', 'vožnji')}`],
    [
      'Potvrda udarom',
      d.confirmed && d.max_shock_ms2 !== null ? `da, ${formatNumber(d.max_shock_ms2, 1)} m/s²` : 'ne',
    ],
    ['Vožnje bez detekcije (zaredom)', String(d.missed_trips)],
    ['Najveća pouzdanost modela', formatPercent(d.max_confidence)],
    ['Prvi put uočeno', formatDate(d.first_seen_at)],
    ['Poslednji put uočeno', formatDate(d.last_seen_at)],
    ['Koordinate', `${d.lat.toFixed(5)}, ${d.lon.toFixed(5)}`],
  ]

  return (
    <section className="page wide">
      <Link to="/">← Mapa</Link>
      <div className="title-row">
        <h1>
          {capitalize(DAMAGE_CLASS_LABEL[d.damage_class])} #{d.id}
        </h1>
        <SeverityBadge level={d.severity_level} score={d.severity_score} />
        <StatusBadge status={d.status} />
        {d.fixed_suggested && <FixedSuggestedBadge />}
      </div>

      <div className="damage-layout">
        <BBoxImage src={d.image_url} alt={`Kadar oštećenja #${d.id}`} />
        <div className="damage-side">
          <dl className="card facts">
            {facts.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {d.fixed_suggested && (
            <div className="card suggest-card">
              <strong>Verovatno popravljeno</strong>
              <p>
                {capitalize(plural(d.missed_trips, 'vožnja je prošla', 'vožnje su prošle', 'vožnji je prošlo'))} pored
                ovog mesta, a model oštećenje nije video. Proveri snimak ili teren, pa potvrdi.
              </p>
              <button type="button" className="button" disabled={saving} onClick={() => changeStatus('fixed')}>
                Potvrdi: popravljeno
              </button>
            </div>
          )}
          <label className="card status-change">
            Status
            <select
              value={d.status}
              disabled={saving}
              onChange={(e) => changeStatus(e.target.value as DamageStatus)}
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {capitalize(DAMAGE_STATUS_LABEL[s])}
                </option>
              ))}
            </select>
            {statusError && <span className="error">{statusError}</span>}
          </label>
        </div>
      </div>

      <ReportCard damage={d} onReport={onReport} />

      <div className="small-map">
        <BaseMap center={[d.lat, d.lon]} zoom={17}>
          <CircleMarker
            center={[d.lat, d.lon]}
            radius={10}
            pathOptions={{ color: '#ffffff', weight: 2, fillColor: SEVERITY_COLOR[d.severity_level], fillOpacity: 0.9 }}
          />
        </BaseMap>
      </div>

      <h2>Istorija detekcija ({d.detections.length})</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Vreme</th>
              <th>Vožnja</th>
              <th>Vrsta</th>
              <th>Pouzdanost</th>
              <th>Udar</th>
              <th>Kadar</th>
            </tr>
          </thead>
          <tbody>
            {d.detections.map((det) => (
              <tr key={det.id}>
                <td>{formatDateTime(det.seen_at)}</td>
                <td>
                  <Link to={`/trips/${det.trip_id}`}>#{det.trip_id}</Link>
                </td>
                <td>{capitalize(DAMAGE_CLASS_LABEL[det.damage_class])}</td>
                <td>{formatPercent(det.confidence)}</td>
                <td>{det.confirmed && det.shock_ms2 !== null ? `${formatNumber(det.shock_ms2, 1)} m/s²` : '–'}</td>
                <td>
                  <a href={det.image_url} target="_blank" rel="noreferrer">
                    slika
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
