import { useCallback, useEffect, useRef, useState } from 'react'
import type { Telemetry, TelemetryAccel, TelemetryGps } from '../api/types'
import { GPS_HOLD_AFTER_S, SHOCK_HINT_MS2 } from '../config'

const GRAVITY_MS2 = 9.81

export interface SensorStatus {
  /** Accuracy of the last GPS fix in meters, null before the first fix. */
  gpsAccuracy: number | null
  gpsError: string | null
  /** Motion events in the last second (0 if the device has no accelerometer). */
  accelHz: number
  /** GPS points and accelerometer samples recorded so far. */
  gpsCount: number
  accelCount: number
  /** performance.now() of the last strong shock, for the on-screen hint. */
  lastShockAt: number | null
}

const INITIAL_STATUS: SensorStatus = {
  gpsAccuracy: null,
  gpsError: null,
  accelHz: 0,
  gpsCount: 0,
  accelCount: 0,
  lastShockAt: null,
}

type MotionPermission = () => Promise<'granted' | 'denied'>

/** iOS asks for motion-sensor permission; it must be called from a click handler. */
export async function requestMotionPermission(): Promise<boolean> {
  const request = (DeviceMotionEvent as unknown as { requestPermission?: MotionPermission }).requestPermission
  if (!request) return true
  return (await request()) === 'granted'
}

const round = (value: number, digits: number) => Number(value.toFixed(digits))

/**
 * GPS (watchPosition) and accelerometer (devicemotion) as telemetry v1.
 * Time t is seconds from t0, the moment video recording started (same clock as the video).
 */
export function useSensors() {
  const [status, setStatus] = useState<SensorStatus>(INITIAL_STATUS)
  const watching = useRef(false)
  const t0 = useRef<number | null>(null)
  const startedAt = useRef('')
  const gps = useRef<TelemetryGps[]>([])
  const accel = useRef<TelemetryAccel[]>([])
  const live = useRef({ ...INITIAL_STATUS, motionEvents: 0 })
  const lastFix = useRef<Omit<TelemetryGps, 't'> | null>(null)
  const stopWatching = useRef<() => void>(() => {})

  useEffect(() => () => stopWatching.current(), [])

  const onPosition = useCallback((position: GeolocationPosition) => {
    const { latitude, longitude, speed, accuracy } = position.coords
    live.current.gpsAccuracy = accuracy
    live.current.gpsError = null
    lastFix.current = { lat: round(latitude, 7), lon: round(longitude, 7), accuracy_m: round(accuracy, 1) }
    if (t0.current === null) return
    const point: TelemetryGps = { t: round((performance.now() - t0.current) / 1000, 3), ...lastFix.current }
    if (speed !== null) point.speed_mps = round(speed, 2)
    gps.current.push(point)
  }, [])

  const onPositionError = useCallback((error: GeolocationPositionError) => {
    live.current.gpsError =
      error.code === error.PERMISSION_DENIED ? 'Pristup lokaciji nije dozvoljen.' : 'GPS trenutno nije dostupan.'
  }, [])

  const onMotion = useCallback((event: DeviceMotionEvent) => {
    const a = event.accelerationIncludingGravity
    if (!a || a.x === null || a.y === null || a.z === null) return
    live.current.motionEvents += 1
    if (Math.hypot(a.x, a.y, a.z) - GRAVITY_MS2 > SHOCK_HINT_MS2) live.current.lastShockAt = performance.now()
    if (t0.current === null) return
    accel.current.push({
      t: round((performance.now() - t0.current) / 1000, 3),
      x: round(a.x, 3),
      y: round(a.y, 3),
      z: round(a.z, 3),
    })
  }, [])

  /** Repeats the last fix when the phone has not reported a new one for a while (it is standing still). */
  const holdPosition = useCallback(() => {
    if (t0.current === null || lastFix.current === null) return
    const t = (performance.now() - t0.current) / 1000
    const lastT = gps.current.at(-1)?.t ?? -Infinity
    if (t - lastT > GPS_HOLD_AFTER_S) gps.current.push({ t: round(t, 3), ...lastFix.current })
  }, [])

  /** Starts listening to GPS and motion (before recording too, to show their status). */
  const watch = useCallback(() => {
    if (watching.current) return
    watching.current = true
    window.addEventListener('devicemotion', onMotion)
    const watchId = navigator.geolocation.watchPosition(onPosition, onPositionError, {
      enableHighAccuracy: true,
      maximumAge: 0,
    })
    // Refresh the on-screen status twice a second (sensor events are far more frequent).
    let lastCount = 0
    const timer = setInterval(() => {
      holdPosition()
      const motion = live.current.motionEvents
      setStatus({
        gpsAccuracy: live.current.gpsAccuracy,
        gpsError: live.current.gpsError,
        accelHz: (motion - lastCount) * 2,
        gpsCount: gps.current.length,
        accelCount: accel.current.length,
        lastShockAt: live.current.lastShockAt,
      })
      lastCount = motion
    }, 500)
    stopWatching.current = () => {
      window.removeEventListener('devicemotion', onMotion)
      navigator.geolocation.clearWatch(watchId)
      clearInterval(timer)
      watching.current = false
    }
  }, [onMotion, onPosition, onPositionError, holdPosition])

  /** Starts collecting samples; `start` is performance.now() at the start of the video. */
  const begin = useCallback((start: number) => {
    gps.current = []
    accel.current = []
    // Wall-clock time of the first video frame (start may be a few ms in the past).
    startedAt.current = new Date(Date.now() - (performance.now() - start)).toISOString()
    t0.current = start
    // The position at the start of the video, so the trip has a point at t = 0.
    if (lastFix.current) gps.current.push({ t: 0, ...lastFix.current })
  }, [])

  /** Stops collecting and returns the telemetry file content. */
  const end = useCallback((): Telemetry => {
    t0.current = null
    return {
      version: 1,
      source: 'phone',
      started_at: startedAt.current,
      gps: gps.current,
      accel: accel.current,
    }
  }, [])

  return { status, watch, begin, end }
}
