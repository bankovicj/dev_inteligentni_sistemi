import { formatPercent } from '../format'

/** Horizontal bar for a 0-1 fraction, with the percentage next to it. */
export default function ProgressBar({ value }: { value: number }) {
  const clamped = Math.min(1, Math.max(0, value))
  return (
    <div className="progress">
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${clamped * 100}%` }} />
      </div>
      <span className="progress-text">{formatPercent(clamped)}</span>
    </div>
  )
}
