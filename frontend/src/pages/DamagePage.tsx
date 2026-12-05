import { useParams } from 'react-router'
import Placeholder from '../components/Placeholder'

export default function DamagePage() {
  const { id } = useParams()
  return (
    <Placeholder title={`Oštećenje #${id}`}>
      Ovde će biti kadar sa okvirom, podaci o oštećenju, istorija detekcija, promena statusa i prijava
      nadležnima.
    </Placeholder>
  )
}
