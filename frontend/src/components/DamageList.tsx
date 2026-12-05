import { useEffect, useRef } from 'react'
import type { DamageOut, DamageSort } from '../api/types'
import { formatDate, formatNumber } from '../format'
import { DAMAGE_CLASS_LABEL, SEVERITY_COLOR, capitalize } from '../labels'
import FixedSuggestedBadge from './FixedSuggestedBadge'
import StatusBadge from './StatusBadge'

interface Props {
  damages: DamageOut[]
  selectedId: number | null
  onSelect: (damage: DamageOut) => void
  /** The list order; each item shows the value it is sorted by. */
  sort: DamageSort
}

function sortValue(d: DamageOut, sort: DamageSort): string {
  if (sort === 'severity') return `ozbiljnost ${formatNumber(d.severity_score)}`
  if (sort === 'last_seen') return `viđeno ${formatDate(d.last_seen_at)}`
  return `prioritet ${formatNumber(d.priority_score)}`
}

/** Damages in the order received (the backend sorts them). */
export default function DamageList({ damages, selectedId, onSelect, sort }: Props) {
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
              <span>{sortValue(d, sort)}</span>
              <span className="badges">
                {d.fixed_suggested && <FixedSuggestedBadge />}
                {d.report_auto && (
                  <span className="badge report-auto" title="Prijavu je sistem napravio sam">
                    automatski
                  </span>
                )}
                <StatusBadge status={d.status} />
              </span>
            </span>
          </button>
        </li>
      ))}
    </ol>
  )
}
