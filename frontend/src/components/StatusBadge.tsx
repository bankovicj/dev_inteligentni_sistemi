import type { DamageStatus } from '../api/types'
import { DAMAGE_STATUS_COLOR, DAMAGE_STATUS_LABEL } from '../labels'

export default function StatusBadge({ status }: { status: DamageStatus }) {
  return (
    <span className="badge" style={{ background: DAMAGE_STATUS_COLOR[status] }}>
      {DAMAGE_STATUS_LABEL[status]}
    </span>
  )
}
