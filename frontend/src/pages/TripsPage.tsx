import { getTrips } from '../api/client'
import TripRow from '../components/TripRow'
import TripUploadForm from '../components/TripUploadForm'
import { POLL_INTERVAL_MS } from '../config'
import { useFetch } from '../hooks/useFetch'
import { useInterval } from '../hooks/useInterval'

export default function TripsPage() {
  const trips = useFetch(getTrips, [])
  const list = trips.data ?? []
  const anyProcessing = list.some((t) => t.status === 'processing')

  useInterval(trips.reload, anyProcessing ? POLL_INTERVAL_MS : null)

  return (
    <section className="page">
      <h1>Vožnje</h1>
      <TripUploadForm onUploaded={(trip) => trips.setData([trip, ...list])} />
      <h2>Sve vožnje{trips.data && ` (${list.length})`}</h2>
      {trips.error && <p className="error">{trips.error}</p>}
      {trips.data && list.length === 0 && (
        <p className="muted">Još nema vožnji. Otpremi snimak ili snimi vožnju telefonom.</p>
      )}
      <ul className="trip-list">
        {list.map((trip) => (
          <TripRow key={trip.id} trip={trip} />
        ))}
      </ul>
    </section>
  )
}
