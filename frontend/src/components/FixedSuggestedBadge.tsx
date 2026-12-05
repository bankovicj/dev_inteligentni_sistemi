import { FIXED_SUGGESTED_LABEL } from '../labels'

/** "Probably fixed": recent trips looked at the spot and did not see the damage. */
export default function FixedSuggestedBadge() {
  return (
    <span className="badge suggest-fixed" title="Poslednje vožnje su prošle ovuda i nisu videle oštećenje">
      {FIXED_SUGGESTED_LABEL}
    </span>
  )
}
