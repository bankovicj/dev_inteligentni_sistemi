import type { SeverityLevel } from '../api/types'
import { SEVERITY_COLOR, SEVERITY_LABEL } from '../labels'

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
    </div>
  )
}
