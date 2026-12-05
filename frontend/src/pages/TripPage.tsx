import { useParams } from 'react-router'
import Placeholder from '../components/Placeholder'

export default function TripPage() {
  const { id } = useParams()
  return (
    <Placeholder title={`Vožnja #${id}`}>
      Ovde će biti ruta vožnje na mapi, detekcije duž rute i statistika obrade.
    </Placeholder>
  )
}
