import type { TripStatus } from '../api/types'
import { TRIP_STATUS_LABEL } from '../labels'

const COLOR: Record<TripStatus, string> = {
  processing: '#1565c0',
  done: '#2e7d32',
  failed: '#c62828',
}

export default function TripStatusBadge({ status }: { status: TripStatus }) {
  return (
    <span className="badge" style={{ background: COLOR[status] }}>
      {TRIP_STATUS_LABEL[status]}
    </span>
  )
}
