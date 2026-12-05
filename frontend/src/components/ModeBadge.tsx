import { getHealth } from '../api/client'
import { useFetch } from '../hooks/useFetch'
import { useInterval } from '../hooks/useInterval'

const HEALTH_REFRESH_MS = 30_000
// While the server is down, check more often so the badge turns back soon after it starts.
const OFFLINE_REFRESH_MS = 5_000

/** Shows which detector the server uses (real model or mock), or that the server is down. */
export default function ModeBadge() {
  const health = useFetch(getHealth, [])
  useInterval(health.reload, health.error ? OFFLINE_REFRESH_MS : HEALTH_REFRESH_MS)

  if (health.error) {
    return (
      <span className="mode-badge offline" title={health.error}>
        <i />
        <span className="mode-text">Server nije dostupan</span>
      </span>
    )
  }
  if (!health.data) return null

  const yolo = health.data.detector === 'yolo'
  return (
    <span
      className={yolo ? 'mode-badge yolo' : 'mode-badge mock'}
      title={
        yolo
          ? 'Detekcija radi pravim YOLO modelom.'
          : 'Detektor je lažan (mock): nalazi su izmišljeni, služi za razvoj i proveru toka.'
      }
    >
      <i />
      <span className="mode-text">Detektor: {yolo ? 'YOLO' : 'mock'}</span>
    </span>
  )
}
