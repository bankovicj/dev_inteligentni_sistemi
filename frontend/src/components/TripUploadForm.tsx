import { useState, type FormEvent } from 'react'
import { uploadTrip } from '../api/client'
import type { TripOut } from '../api/types'
import { MAX_UPLOAD_MB } from '../config'
import ProgressBar from './ProgressBar'

interface Props {
  onUploaded: (trip: TripOut) => void
}

export default function TripUploadForm({ onUploaded }: Props) {
  const [video, setVideo] = useState<File | null>(null)
  const [telemetry, setTelemetry] = useState<File | null>(null)
  const [name, setName] = useState('')
  const [offset, setOffset] = useState('0')
  const [progress, setProgress] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [formKey, setFormKey] = useState(0)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!video || !telemetry) return
    if (video.size > MAX_UPLOAD_MB * 1024 * 1024) {
      setError(`Video je veći od ${MAX_UPLOAD_MB} MB.`)
      return
    }
    setError(null)
    setProgress(0)
    try {
      const trip = await uploadTrip(
        { video, telemetry, name: name.trim() || undefined, video_offset_s: Number(offset) || 0 },
        setProgress,
      )
      onUploaded(trip)
      setVideo(null)
      setTelemetry(null)
      setName('')
      setOffset('0')
      setFormKey((k) => k + 1) // clears the file inputs
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Otpremanje nije uspelo.')
    } finally {
      setProgress(null)
    }
  }

  const uploading = progress !== null

  return (
    <form key={formKey} className="card upload-form" onSubmit={submit}>
      <h2>Nova vožnja</h2>
      <div className="form-grid">
        <label>
          Video (.mp4, .mov, .webm)
          <input
            type="file"
            accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
            required
            disabled={uploading}
            onChange={(e) => setVideo(e.target.files?.[0] ?? null)}
          />
        </label>
        <label>
          Telemetrija (.json)
          <input
            type="file"
            accept=".json,application/json"
            required
            disabled={uploading}
            onChange={(e) => setTelemetry(e.target.files?.[0] ?? null)}
          />
        </label>
        <label>
          Naziv (opciono)
          <input
            type="text"
            placeholder="npr. Bulevar Nemanjića – jutro"
            value={name}
            disabled={uploading}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <label>
          Pomeraj videa u odnosu na telemetriju (s)
          <input
            type="number"
            step="0.1"
            value={offset}
            disabled={uploading}
            onChange={(e) => setOffset(e.target.value)}
          />
        </label>
      </div>
      {error && <p className="error">{error}</p>}
      <div className="form-actions">
        {uploading && <ProgressBar value={progress} />}
        <button type="submit" className="button" disabled={uploading || !video || !telemetry}>
          {uploading ? 'Otpremanje…' : 'Otpremi'}
        </button>
      </div>
    </form>
  )
}
