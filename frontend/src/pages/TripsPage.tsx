import { Link } from 'react-router'
import { getTrips } from '../api/client'
import StateMessage, { LoadError } from '../components/StateMessage'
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
      {trips.error && !trips.data && (
        <LoadError what="Vožnje" error={trips.error} status={trips.errorStatus} onRetry={trips.reload} />
      )}
      {trips.data && list.length === 0 && (
        <StateMessage
          title="Još nema vožnji"
          actions={
            <Link to="/record" className="button secondary">
              Snimi vožnju telefonom
            </Link>
          }
        >
          Otpremi video i telemetriju formom iznad ili snimi vožnju telefonom. Posle obrade se oštećenja pojave na
          mapi.
        </StateMessage>
      )}
      <ul className="trip-list">
        {list.map((trip) => (
          <TripRow key={trip.id} trip={trip} />
        ))}
      </ul>
    </section>
  )
}
