import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { uploadTrip } from '../api/client'
import type { Telemetry } from '../api/types'
import ProgressBar from '../components/ProgressBar'
import { formatClock, formatDateTime, formatDuration, formatNumber } from '../format'
import { useInterval } from '../hooks/useInterval'
import { useCamera } from '../recording/useCamera'
import { requestMotionPermission, useSensors } from '../recording/useSensors'

type Stage = 'intro' | 'ready' | 'recording' | 'review' | 'uploading'

interface Recording {
  video: Blob
  telemetry: Telemetry
  durationS: number
}

const SHOCK_HINT_VISIBLE_MS = 1000

function download(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = fileName
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}

function videoExtension(video: Blob) {
  return video.type.includes('mp4') ? 'mp4' : 'webm'
}

export default function RecordPage() {
  const navigate = useNavigate()
  const camera = useCamera()
  const sensors = useSensors()
  const [stage, setStage] = useState<Stage>('intro')
  const [error, setError] = useState<string | null>(null)
  const [startedAt, setStartedAt] = useState(0)
  const [now, setNow] = useState(0)
  const [recording, setRecording] = useState<Recording | null>(null)
  const [name, setName] = useState('')
  const [progress, setProgress] = useState(0)
  const [wakeLock, setWakeLock] = useState<WakeLockSentinel | null>(null)

  useInterval(() => setNow(performance.now()), stage === 'recording' ? 250 : null)

  async function allow() {
    setError(null)
    if (!window.isSecureContext) {
      setError('Kamera i senzori rade samo preko HTTPS veze (ngrok link) ili na localhost-u.')
      return
    }
    try {
      // iOS shows the motion prompt only when asked directly from the click.
      const motionAllowed = await requestMotionPermission()
      await camera.open()
      sensors.watch()
      if (!motionAllowed) setError('Pristup senzorima pokreta nije dozvoljen; snimak neće imati akcelerometar.')
      setStage('ready')
    } catch {
      setError('Pristup kameri nije dozvoljen ili kamera nije dostupna.')
    }
  }

  async function start() {
    setError(null)
    try {
      const t0 = await camera.start()
      sensors.begin(t0)
      setStartedAt(t0)
      setNow(t0)
      setStage('recording')
      setWakeLock(await navigator.wakeLock?.request('screen').catch(() => null) ?? null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Snimanje nije moglo da počne.')
    }
  }

  async function stop() {
    const durationS = (performance.now() - startedAt) / 1000
    const video = await camera.stop()
    const telemetry = sensors.end()
    wakeLock?.release().catch(() => undefined)
    setWakeLock(null)
    setRecording({ video, telemetry, durationS })
    setName(`Vožnja ${formatDateTime(telemetry.started_at)}`)
    setStage('review')
  }

  async function upload() {
    if (!recording) return
    setError(null)
    setProgress(0)
    setStage('uploading')
    try {
      const trip = await uploadTrip(
        {
          video: recording.video,
          telemetry: new Blob([JSON.stringify(recording.telemetry)], { type: 'application/json' }),
          name: name.trim() || undefined,
        },
        setProgress,
      )
      navigate(`/trips/${trip.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Otpremanje nije uspelo.')
      setStage('review')
    }
  }

  function saveToDevice() {
    if (!recording) return
    download(recording.video, `video.${videoExtension(recording.video)}`)
    download(new Blob([JSON.stringify(recording.telemetry)], { type: 'application/json' }), 'telemetry.json')
  }

  function discard() {
    setRecording(null)
    setError(null)
    setStage('ready')
  }

  const s = sensors.status
  const shock = s.lastShockAt !== null && performance.now() - s.lastShockAt < SHOCK_HINT_VISIBLE_MS
  const gpsPoints = recording?.telemetry.gps.length ?? 0

  return (
    <div className="record">
      <video ref={camera.videoRef} className="record-preview" autoPlay muted playsInline />

      <Link to="/" className="record-back">
        ← RupAI
      </Link>

      {stage === 'intro' && (
        <div className="record-panel">
          <h1>Snimanje vožnje</h1>
          <ol>
            <li>Stavi telefon u držač, položeno, tako da kamera gleda put ispred vozila.</li>
            <li>Dozvoli pristup kameri, lokaciji i senzorima pokreta.</li>
            <li>Pritisni „Start“ i vozi. Ekran mora ostati upaljen, a stranica otvorena.</li>
            <li>Posle „Stop“ vožnja se šalje na server i obrađuje.</li>
          </ol>
          <button type="button" className="button big" onClick={allow}>
            Dozvoli pristup
          </button>
        </div>
      )}

      {(stage === 'ready' || stage === 'recording') && (
        <>
          <div className="record-hud">
            {stage === 'recording' && (
              <div className="rec">● REC {formatClock((now - startedAt) / 1000)}</div>
            )}
            <div>
              GPS:{' '}
              {s.gpsError ??
                (s.gpsAccuracy === null ? 'čeka se signal…' : `±${formatNumber(s.gpsAccuracy)} m`)}
              {stage === 'recording' && ` · ${s.gpsCount} tačaka`}
            </div>
            <div>Akcelerometar: {s.accelHz > 0 ? `${s.accelHz} Hz` : 'nema podataka'}</div>
          </div>
          {shock && <div className="record-shock">udar!</div>}
          <div className="record-controls">
            {stage === 'ready' ? (
              <button type="button" className="record-button" onClick={start} aria-label="Start">
                Start
              </button>
            ) : (
              <button type="button" className="record-button stop" onClick={stop} aria-label="Stop">
                Stop
              </button>
            )}
          </div>
        </>
      )}

      {stage === 'review' && recording && (
        <div className="record-panel">
          <h1>Snimak je spreman</h1>
          <p>
            {formatDuration(recording.durationS)} · {gpsPoints} GPS tačaka ·{' '}
            {recording.telemetry.accel?.length ?? 0} uzoraka akcelerometra ·{' '}
            {formatNumber(recording.video.size / 1024 / 1024, 1)} MB
          </p>
          {gpsPoints < 2 && (
            <p className="error">
              Snimak ima manje od 2 GPS tačke, pa ga server ne može obraditi. Sačekaj GPS signal pre starta.
            </p>
          )}
          <label className="record-name">
            Naziv vožnje
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <div className="record-actions">
            <button type="button" className="button big" onClick={upload} disabled={gpsPoints < 2}>
              Otpremi
            </button>
            <button type="button" className="button secondary" onClick={saveToDevice}>
              Sačuvaj na telefon
            </button>
            <button type="button" className="button secondary" onClick={discard}>
              Odbaci
            </button>
          </div>
        </div>
      )}

      {stage === 'uploading' && (
        <div className="record-panel">
          <h1>Otpremanje…</h1>
          <ProgressBar value={progress} />
          <p className="muted">Ne zatvaraj stranicu dok se otpremanje ne završi.</p>
        </div>
      )}

      {error && <div className="record-error">{error}</div>}
    </div>
  )
}
