import { Polyline } from 'react-leaflet'
import { Link, useParams } from 'react-router'
import { getTrip, getTripDetections } from '../api/client'
import type { DetectionOut, LatLon } from '../api/types'
import BaseMap from '../components/BaseMap'
import DetectionMarker from '../components/DetectionMarker'
import FitBounds from '../components/FitBounds'
import ProgressBar from '../components/ProgressBar'
import StateMessage, { LoadError } from '../components/StateMessage'
import TripStatusBadge from '../components/TripStatusBadge'
import { POLL_INTERVAL_MS } from '../config'
import { formatDateTime, formatDistance, formatDuration, formatNumber, formatPercent, plural } from '../format'
import { useFetch } from '../hooks/useFetch'
import { useInterval } from '../hooks/useInterval'
import { DAMAGE_CLASS_LABEL, DAMAGE_GROUP_COLOR, capitalize } from '../labels'

export default function TripPage() {
  const { id = '' } = useParams()
  const trip = useFetch(() => getTrip(id), [id])
  const status = trip.data?.status
  const detections = useFetch<DetectionOut[] | null>(
    () => (status === 'done' ? getTripDetections(id) : Promise.resolve(null)),
    [id, status],
  )

  useInterval(trip.reload, status === 'processing' ? POLL_INTERVAL_MS : null)

  if (trip.error && !trip.data) {
    return (
      <section className="page">
        <LoadError
          what={`Vožnja #${id}`}
          error={trip.error}
          status={trip.errorStatus}
          onRetry={trip.reload}
          back={{ to: '/trips', label: 'Sve vožnje' }}
        />
      </section>
    )
  }
  if (!trip.data) return <section className="page muted">Učitavanje…</section>

  const t = trip.data
  const list = detections.data ?? []
  // Without a route (e.g. its telemetry file is missing) the map fits the detections instead.
  const fitPoints: LatLon[] = t.route.length > 0 ? t.route : list.map((d) => [d.lat, d.lon])
  const stats: [string, string | number][] = [
    ['Početak vožnje', formatDateTime(t.started_at)],
    ['Trajanje', formatDuration(t.duration_s)],
    ['Pređeno', formatDistance(t.distance_m)],
    ['Obrađeno kadrova', t.frames_processed],
    ['Detekcija', t.detections_count],
    ['Potvrđeno udarom', t.confirmed_count],
    ['Udara (akcelerometar)', t.shocks_count],
    ['Novih oštećenja', t.new_damages_count],
    ['Automatski prijavljeno', t.auto_reported_count],
  ]

  return (
    <section className="page wide">
      <Link to="/trips">← Sve vožnje</Link>
      <div className="title-row">
        <h1>{t.name}</h1>
        <TripStatusBadge status={t.status} />
      </div>
      {t.status === 'processing' && (
        <div className="card">
          <p>Obrada je u toku. Stranica se sama osvežava.</p>
          <ProgressBar value={t.progress} />
        </div>
      )}
      {t.status === 'failed' && <p className="error">{t.error ?? 'Obrada nije uspela.'}</p>}
      {t.status === 'done' && t.auto_reported_count > 0 && (
        <p className="card trip-notice">
          Sistem je posle ove vožnje automatski prijavio{' '}
          <strong>{plural(t.auto_reported_count, 'oštećenje', 'oštećenja', 'oštećenja')}</strong> (ozbiljna i
          potvrđena udarom ili sa više vožnji). Tekst prijave je na detalju oštećenja.
        </p>
      )}

      <div className="trip-layout">
        <div className="trip-map">
          <BaseMap>
            {t.route.length > 1 && <Polyline positions={t.route} pathOptions={{ color: '#1f2933', weight: 4 }} />}
            {list.map((d) => (
              <DetectionMarker key={d.id} detection={d} />
            ))}
            <FitBounds points={fitPoints} />
          </BaseMap>
          <div className="legend">
            <span>
              <i style={{ background: DAMAGE_GROUP_COLOR.pothole }} />
              rupa
            </span>
            <span>
              <i style={{ background: DAMAGE_GROUP_COLOR.crack }} />
              pukotina
            </span>
            <span>
              <i style={{ background: '#ffffff', border: '2px dashed #52606d' }} />
              nepotvrđeno
            </span>
          </div>
        </div>
        <dl className="card facts">
          {stats.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </div>

      {t.status === 'done' && (
        <>
          <h2>Detekcije ({list.length})</h2>
          {detections.error && (
            <StateMessage
              tone="error"
              title="Detekcije nisu učitane"
              actions={
                <button type="button" className="button" onClick={detections.reload}>
                  Pokušaj ponovo
                </button>
              }
            >
              {detections.error}
            </StateMessage>
          )}
          {detections.data && list.length === 0 && (
            <StateMessage title="U ovoj vožnji nema detekcija">
              Model nije prepoznao nijedno oštećenje iznad praga pouzdanosti. Ruta je i dalje na mapi.
            </StateMessage>
          )}
          {list.length > 0 && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Vreme u videu</th>
                    <th>Vrsta</th>
                    <th>Pouzdanost</th>
                    <th>Udar</th>
                    <th>Oštećenje</th>
                    <th>Kadar</th>
                  </tr>
                </thead>
                <tbody>
                  {list.map((d) => (
                    <tr key={d.id}>
                      <td>{formatNumber(d.t, 1)} s</td>
                      <td>{capitalize(DAMAGE_CLASS_LABEL[d.damage_class])}</td>
                      <td>{formatPercent(d.confidence)}</td>
                      <td>{d.confirmed && d.shock_ms2 !== null ? `${formatNumber(d.shock_ms2, 1)} m/s²` : '–'}</td>
                      <td>
                        <Link to={`/damages/${d.damage_id}`}>#{d.damage_id}</Link>
                      </td>
                      <td>
                        <a href={d.image_url} target="_blank" rel="noreferrer">
                          slika
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  )
}
