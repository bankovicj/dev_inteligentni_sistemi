import { Link } from 'react-router'
import StateMessage from '../components/StateMessage'

export default function NotFoundPage() {
  return (
    <section className="page">
      <StateMessage
        title="Stranica ne postoji"
        actions={
          <Link to="/" className="button">
            Nazad na mapu
          </Link>
        }
      >
        Proveri adresu ili izaberi stranicu u meniju.
      </StateMessage>
    </section>
  )
}
