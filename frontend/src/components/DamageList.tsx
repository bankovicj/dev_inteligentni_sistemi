import { useEffect, useRef } from 'react'
import type { DamageOut } from '../api/types'
import { formatNumber } from '../format'
import { DAMAGE_CLASS_LABEL, SEVERITY_COLOR, capitalize } from '../labels'
import FixedSuggestedBadge from './FixedSuggestedBadge'
import StatusBadge from './StatusBadge'

interface Props {
  damages: DamageOut[]
  selectedId: number | null
  onSelect: (damage: DamageOut) => void
}

/** Damages in the order received (the backend sorts them by priority). */
export default function DamageList({ damages, selectedId, onSelect }: Props) {
  const selectedRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    selectedRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [selectedId])

  return (
    <ol className="damage-list">
      {damages.map((d, index) => (
        <li key={d.id}>
          <button
            type="button"
            ref={d.id === selectedId ? selectedRef : undefined}
            className={d.id === selectedId ? 'damage-item selected' : 'damage-item'}
            style={{ borderLeftColor: SEVERITY_COLOR[d.severity_level] }}
            onClick={() => onSelect(d)}
          >
            <span className="damage-item-title">
              {index + 1}. {capitalize(DAMAGE_CLASS_LABEL[d.damage_class])}
            </span>
            <span className="muted">{d.street ?? 'Nepoznata ulica'}</span>
            <span className="damage-item-meta">
              <span>prioritet {formatNumber(d.priority_score)}</span>
              <span className="badges">
                {d.fixed_suggested && <FixedSuggestedBadge />}
                <StatusBadge status={d.status} />
              </span>
            </span>
          </button>
        </li>
      ))}
    </ol>
  )
}
