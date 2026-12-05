import type { SeverityLevel } from '../api/types'
import { FIXED_SUGGESTED_COLOR, FIXED_SUGGESTED_LABEL, REPORTED_RING_COLOR, SEVERITY_COLOR, SEVERITY_LABEL } from '../labels'

const LEVELS: SeverityLevel[] = ['low', 'medium', 'high']

export default function SeverityLegend() {
  return (
    <div className="legend">
      {LEVELS.map((level) => (
        <span key={level}>
          <i style={{ background: SEVERITY_COLOR[level] }} />
          {SEVERITY_LABEL[level]}
        </span>
      ))}
      <span>
        <i style={{ background: '#ffffff', border: `3px solid ${REPORTED_RING_COLOR}` }} />
        prijavljeno
      </span>
      <span>
        <i style={{ background: '#ffffff', border: `2px dashed ${FIXED_SUGGESTED_COLOR}` }} />
        {FIXED_SUGGESTED_LABEL}
      </span>
    </div>
  )
}
