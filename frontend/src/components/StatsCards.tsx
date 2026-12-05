import type { StatsOut } from '../api/types'
import { SEVERITY_COLOR } from '../labels'

export default function StatsCards({ stats }: { stats: StatsOut }) {
  const cards = [
    { label: 'Oštećenja', value: stats.damages_total },
    { label: 'Visoka ozbiljnost', value: stats.by_severity.high, color: SEVERITY_COLOR.high },
    { label: 'Udarne rupe', value: stats.by_class.pothole },
    { label: 'Prijavljeno', value: stats.by_status.reported },
    { label: 'Vožnje', value: stats.trips_total },
  ]
  return (
    <div className="stats-cards">
      {cards.map((card) => (
        <div key={card.label} className="stat-card">
          <span className="stat-label">{card.label}</span>
          <span className="stat-value" style={{ color: card.color }}>
            {card.value}
          </span>
        </div>
      ))}
    </div>
  )
}
