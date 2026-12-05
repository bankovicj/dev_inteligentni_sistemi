import { useEffect, useState } from 'react'
import { detectImage, getHealth } from '../api/client'
import type { DetectOut } from '../api/types'
import BBoxImage from '../components/BBoxImage'
import { MAX_IMAGE_MB } from '../config'
import { formatNumber, formatPercent } from '../format'
import { useFetch } from '../hooks/useFetch'
import { DAMAGE_CLASS_LABEL, DAMAGE_GROUP_COLOR, capitalize, damageGroup } from '../labels'

const ACCEPT = '.jpg,.jpeg,.png,image/jpeg,image/png'

export default function DetectPage() {
  const health = useFetch(getHealth, [])
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [result, setResult] = useState<DetectOut | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Object URL of the chosen image, released when a new one is chosen.
  useEffect(() => {
    if (!file) return
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  async function choose(chosen: File | undefined) {
    if (!chosen) return
    setResult(null)
    setError(null)
    if (chosen.size > MAX_IMAGE_MB * 1024 * 1024) {
      setFile(null)
      setPreview(null)
      setError(`Slika je veća od ${MAX_IMAGE_MB} MB.`)
      return
    }
    setFile(chosen)
    setLoading(true)
    try {
      setResult(await detectImage(chosen))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Detekcija nije uspela.')
    } finally {
      setLoading(false)
    }
  }

  const boxes =
    result?.detections.map((d) => ({
      bbox: d.bbox,
      label: `${DAMAGE_CLASS_LABEL[d.damage_class]} ${formatPercent(d.confidence)}`,
      color: DAMAGE_GROUP_COLOR[damageGroup(d.damage_class)],
    })) ?? []

  return (
    <section className="page wide">
      <h1>Detekcija na slici</h1>
      <p className="muted">
        Otpremi fotografiju puta (.jpg ili .png, do {MAX_IMAGE_MB} MB) i vidi šta model na njoj prepoznaje. Ništa
        se ne čuva na serveru.
      </p>
      {health.data?.detector === 'mock' && (
        <p className="notice">
          Server radi u mock režimu: okvir je izmišljen i ne dolazi iz modela. Za pravi model pokreni server sa
          DETECTOR=yolo.
        </p>
      )}

      <label className="card file-pick">
        <span className="button">{file ? 'Izaberi drugu sliku' : 'Izaberi sliku'}</span>
        <span className="muted">{file ? file.name : 'Na telefonu se može i fotografisati.'}</span>
        <input
          type="file"
          accept={ACCEPT}
          disabled={loading}
          onChange={(e) => {
            void choose(e.target.files?.[0])
            e.target.value = '' // allows choosing the same file again
          }}
        />
      </label>

      {error && <p className="error">{error}</p>}

      {preview && (
        <div className="damage-layout detect-layout">
          <BBoxImage src={preview} alt="Otpremljena slika" boxes={boxes} />
          <div className="card">
            {loading && <p className="muted">Model analizira sliku…</p>}
            {result && (
              <>
                <h2>
                  {result.detections.length === 0
                    ? 'Nema prepoznatih oštećenja'
                    : `Prepoznato: ${result.detections.length}`}
                </h2>
                {result.detections.length > 0 && (
                  <table>
                    <thead>
                      <tr>
                        <th>Vrsta</th>
                        <th>Pouzdanost</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.detections.map((d, i) => (
                        <tr key={i}>
                          <td>
                            <i
                              className="dot"
                              style={{ background: DAMAGE_GROUP_COLOR[damageGroup(d.damage_class)] }}
                            />
                            {capitalize(DAMAGE_CLASS_LABEL[d.damage_class])}
                          </td>
                          <td>{formatPercent(d.confidence)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                <p className="muted small">
                  Vreme modela: {formatNumber(result.inference_ms)} ms · slika {result.width}×{result.height}
                </p>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}
