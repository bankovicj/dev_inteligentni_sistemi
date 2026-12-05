interface Props {
  src: string | null
  alt: string
}

/**
 * Video frame of a detection. The backend already draws the bounding box on the saved frame,
 * so a plain image is enough; a click opens the full-size frame.
 */
export default function BBoxImage({ src, alt }: Props) {
  if (!src) return <div className="frame-placeholder">Nema snimka kadra</div>
  return (
    <a href={src} target="_blank" rel="noreferrer" className="frame">
      <img src={src} alt={alt} />
    </a>
  )
}
