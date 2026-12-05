import { useEffect } from 'react'
import { useMap } from 'react-leaflet'
import type { LatLon } from '../api/types'

const MIN_ZOOM_ON_FLY = 16

/** Moves the surrounding map to `target` whenever it changes. */
export default function FlyTo({ target }: { target: LatLon | null }) {
  const map = useMap()
  const lat = target?.[0]
  const lon = target?.[1]

  useEffect(() => {
    if (lat === undefined || lon === undefined) return
    map.flyTo([lat, lon], Math.max(map.getZoom(), MIN_ZOOM_ON_FLY), { duration: 0.6 })
  }, [map, lat, lon])

  return null
}
