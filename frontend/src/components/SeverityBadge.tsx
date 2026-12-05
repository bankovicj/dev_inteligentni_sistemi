import type { SeverityLevel } from '../api/types'
import { formatNumber } from '../format'
import { SEVERITY_COLOR, SEVERITY_LABEL } from '../labels'

interface Props {
  level: SeverityLevel
  score?: number
}

export default function SeverityBadge({ level, score }: Props) {
  return (
    <span className="badge" style={{ background: SEVERITY_COLOR[level] }} title="Ozbiljnost (0–100)">
      {SEVERITY_LABEL[level]}
      {score !== undefined && ` ${formatNumber(score)}`}
    </span>
  )
}
