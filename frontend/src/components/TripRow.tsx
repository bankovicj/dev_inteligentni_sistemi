import { Link } from 'react-router'
import type { TripOut } from '../api/types'
import { formatDateTime, formatDistance, formatDuration, plural } from '../format'
import ProgressBar from './ProgressBar'
import TripStatusBadge from './TripStatusBadge'

export default function TripRow({ trip }: { trip: TripOut }) {
  return (
    <li className="card trip-row">
      <div className="trip-row-head">
        <Link to={`/trips/${trip.id}`} className="trip-name">
          {trip.name}
        </Link>
        <TripStatusBadge status={trip.status} />
      </div>
      <div className="muted small">Otpremljeno {formatDateTime(trip.created_at)}</div>
      {trip.status === 'processing' && <ProgressBar value={trip.progress} />}
      {trip.status === 'failed' && <p className="error">{trip.error ?? 'Obrada nije uspela.'}</p>}
      {trip.status === 'done' && (
        <div className="muted">
          {formatDuration(trip.duration_s)} · {formatDistance(trip.distance_m)} ·{' '}
          {plural(trip.detections_count, 'detekcija', 'detekcije', 'detekcija')} ·{' '}
          {plural(trip.new_damages_count, 'novo oštećenje', 'nova oštećenja', 'novih oštećenja')} ·{' '}
          {plural(trip.auto_reported_count, 'auto-prijava', 'auto-prijave', 'auto-prijava')}
        </div>
      )}
    </li>
  )
}
