import { useCallback, useEffect, useRef, useState } from 'react'
import { RECORDING_BITS_PER_SECOND, RECORDING_MIME_TYPES } from '../config'

/** Rear camera preview + MediaRecorder. `start` resolves with the moment recording really began. */
export function useCamera() {
  const videoRef = useRef<HTMLVideoElement>(null)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])

  const open = useCallback(async () => {
    const media = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    })
    setStream(media)
  }, [])

  useEffect(() => {
    if (videoRef.current && stream) videoRef.current.srcObject = stream
  }, [stream])

  // Release the camera when the page is left.
  useEffect(() => {
    return () => {
      if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
      stream?.getTracks().forEach((track) => track.stop())
    }
  }, [stream])

  /** Starts recording; resolves with performance.now() at the moment the recorder started. */
  const start = useCallback((): Promise<number> => {
    if (!stream) return Promise.reject(new Error('Kamera nije uključena.'))
    const mimeType = RECORDING_MIME_TYPES.find((type) => MediaRecorder.isTypeSupported(type))
    const recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: RECORDING_BITS_PER_SECOND })
    chunksRef.current = []
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data)
    }
    recorderRef.current = recorder
    return new Promise((resolve) => {
      recorder.onstart = () => resolve(performance.now())
      recorder.start(1000)
    })
  }, [stream])

  /** Stops recording and returns the whole video. */
  const stop = useCallback((): Promise<Blob> => {
    const recorder = recorderRef.current
    if (!recorder || recorder.state === 'inactive') return Promise.reject(new Error('Snimanje nije pokrenuto.'))
    return new Promise((resolve) => {
      recorder.onstop = () => resolve(new Blob(chunksRef.current, { type: recorder.mimeType }))
      recorder.stop()
    })
  }, [])

  return { videoRef, ready: stream !== null, open, start, stop }
}
