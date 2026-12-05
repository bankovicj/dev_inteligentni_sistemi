import type { TopStreet } from '../api/types'
import { formatNumber, plural } from '../format'

interface Props {
  streets: TopStreet[]
  onSelect: (street: TopStreet) => void
}

/** Streets with the most active damages (from the statistics), folded by default. */
export default function TopStreets({ streets, onSelect }: Props) {
  if (streets.length === 0) return null
  return (
    <details className="top-streets">
      <summary>Ulice sa najviše oštećenja</summary>
      <ol>
        {streets.map((s) => (
          <li key={`${s.street}|${s.district ?? ''}`}>
            <button type="button" onClick={() => onSelect(s)} title="Prikaži najhitnije oštećenje u ovoj ulici">
              <span className="top-street-name">
                {s.street}
                {s.district && <span className="muted">, {s.district}</span>}
              </span>
              <span className="muted small">
                {plural(s.count, 'oštećenje', 'oštećenja', 'oštećenja')} · prosečna ozbiljnost{' '}
                {formatNumber(s.avg_severity)}
              </span>
            </button>
          </li>
        ))}
      </ol>
    </details>
  )
}
