import { useState, type FormEvent } from 'react'
import { uploadTrip } from '../api/client'
import type { TripOut } from '../api/types'
import { MAX_UPLOAD_MB } from '../config'
import { formatFileSize } from '../format'
import ProgressBar from './ProgressBar'

interface Props {
  onUploaded: (trip: TripOut) => void
}

interface FileFieldProps {
  label: string
  accept: string
  file: File | null
  disabled: boolean
  onChange: (file: File | null) => void
}

/** File input with our own button and text (the native one is in the browser's language). */
function FileField({ label, accept, file, disabled, onChange }: FileFieldProps) {
  return (
    <label className={disabled ? 'file-field disabled' : 'file-field'}>
      {label}
      <span className="file-field-row">
        <span className="button secondary">{file ? 'Promeni' : 'Izaberi fajl'}</span>
        <span className={file ? 'file-name' : 'file-name muted'}>
          {file ? `${file.name} (${formatFileSize(file.size)})` : 'nije izabran'}
        </span>
      </span>
      <input
        type="file"
        accept={accept}
        disabled={disabled}
        onChange={(e) => onChange(e.target.files?.[0] ?? null)}
      />
    </label>
  )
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
        <FileField
          label="Video (.mp4, .mov, .webm)"
          accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
          file={video}
          disabled={uploading}
          onChange={setVideo}
        />
        <FileField
          label="Telemetrija (.json)"
          accept=".json,application/json"
          file={telemetry}
          disabled={uploading}
          onChange={setTelemetry}
        />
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
