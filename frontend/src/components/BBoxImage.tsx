import type { BBox } from '../api/types'

export interface ImageBox {
  bbox: BBox
  label: string
  color: string
}

interface Props {
  src: string | null
  alt: string
  /** Boxes drawn over the image. Saved video frames already have the box drawn by the backend. */
  boxes?: ImageBox[]
}

/** Boxes closer than this to the top edge get their label inside the box. */
const LABEL_INSIDE_BELOW_Y = 0.06

/** Image with optional bounding boxes (normalized [x, y, w, h]); a click opens the full-size image. */
export default function BBoxImage({ src, alt, boxes = [] }: Props) {
  if (!src) return <div className="frame-placeholder">Nema snimka kadra</div>
  return (
    <a href={src} target="_blank" rel="noreferrer" className="frame">
      <img src={src} alt={alt} />
      {boxes.map((box, i) => {
        const [x, y, w, h] = box.bbox
        return (
          <span
            key={i}
            className="bbox"
            style={{
              left: `${x * 100}%`,
              top: `${y * 100}%`,
              width: `${w * 100}%`,
              height: `${h * 100}%`,
              borderColor: box.color,
            }}
          >
            <span
              className={y < LABEL_INSIDE_BELOW_Y ? 'bbox-label inside' : 'bbox-label'}
              style={{ background: box.color }}
            >
              {box.label}
            </span>
          </span>
        )
      })}
    </a>
  )
}
