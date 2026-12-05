import { Link } from 'react-router'

export default function NotFoundPage() {
  return (
    <section className="page">
      <h1>Stranica ne postoji</h1>
      <p>
        <Link to="/">Nazad na mapu</Link>
      </p>
    </section>
  )
}
