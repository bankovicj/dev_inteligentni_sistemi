/** How often a trip in processing is refreshed. */
export const POLL_INTERVAL_MS = 2000

/** Upload limit accepted by the backend. */
export const MAX_UPLOAD_MB = 300

/** Recording: preferred MediaRecorder formats, in order (iOS Safari gives mp4, Android Chrome webm or mp4). */
export const RECORDING_MIME_TYPES = ['video/mp4', 'video/webm;codecs=vp9', 'video/webm']

/** ~2.5 Mbps is about 20 MB per minute of video. */
export const RECORDING_BITS_PER_SECOND = 2_500_000

/** Show the "shock!" hint when |a| minus gravity exceeds this (m/s²); only a check that the sensor works. */
export const SHOCK_HINT_MS2 = 3

/**
 * Some phones report a position only when it changes. If no GPS fix arrives for this many seconds
 * while recording, the last known position is repeated, so a standing phone still yields ~1 point per 2 s.
 */
export const GPS_HOLD_AFTER_S = 2

/** Largest image accepted for single-image detection. */
export const MAX_IMAGE_MB = 20
