import { useEffect } from 'react'
import { useMap } from 'react-leaflet'
import type { LatLon } from '../api/types'

/** Zooms the surrounding map so that all `points` are visible (once per new set of points). */
export default function FitBounds({ points }: { points: LatLon[] }) {
  const map = useMap()
  const key = points.length > 0 ? `${points.length}:${points[0]}:${points[points.length - 1]}` : ''

  useEffect(() => {
    if (points.length === 0) return
    map.fitBounds(points, { padding: [30, 30], maxZoom: 17 })
    // `key` identifies the point set; `points` itself is a new array on every render.
  }, [map, key])

  return null
}
