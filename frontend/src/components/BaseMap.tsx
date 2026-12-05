import type { ReactNode } from 'react'
import { MapContainer, TileLayer } from 'react-leaflet'
import type { LatLon } from '../api/types'
import { DEFAULT_ZOOM, NIS_CENTER, OSM_ATTRIBUTION, OSM_TILE_URL } from '../map'

interface Props {
  center?: LatLon
  zoom?: number
  children?: ReactNode
}

/** Leaflet map with OpenStreetMap tiles; fills its parent element. */
export default function BaseMap({ center = NIS_CENTER, zoom = DEFAULT_ZOOM, children }: Props) {
  return (
    <MapContainer center={center} zoom={zoom} className="base-map">
      <TileLayer url={OSM_TILE_URL} attribution={OSM_ATTRIBUTION} />
      {children}
    </MapContainer>
  )
}
