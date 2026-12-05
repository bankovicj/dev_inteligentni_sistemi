import { useRef, useState } from 'react'
import { createReport } from '../api/client'
import type { DamageDetail, ReportOut } from '../api/types'
import { download } from '../download'
import { formatDateTime } from '../format'

interface Props {
  damage: DamageDetail
  onReport: (report: ReportOut) => void
}

/** The report to the road authority: shown if it exists, generated on request otherwise. */
export default function ReportCard({ damage, onReport }: Props) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const textRef = useRef<HTMLPreElement>(null)
  const report = damage.report
  // The backend refuses reports for fixed and rejected damages (409).
  const closed = damage.status === 'fixed' || damage.status === 'rejected'

  async function generate() {
    setBusy(true)
    setError(null)
    setCopied(false)
    try {
      onReport(await createReport(damage.id))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Prijava nije napravljena.')
    } finally {
      setBusy(false)
    }
  }

  async function copy() {
    if (!report) return
    let ok = false
    try {
      await navigator.clipboard.writeText(report.text)
      ok = true
    } catch {
      // The Clipboard API exists only on HTTPS and localhost (not on http://<LAN IP>):
      // select the text and use the older copy command instead.
      if (textRef.current) {
        window.getSelection()?.selectAllChildren(textRef.current)
        ok = document.execCommand('copy')
      }
    }
    setCopied(ok)
    setError(ok ? null : 'Kopiranje nije uspelo. Tekst je označen, kopiraj ga ručno (Ctrl+C).')
  }

  function save() {
    if (!report) return
    download(new Blob([report.text], { type: 'text/plain;charset=utf-8' }), `prijava-ostecenje-${damage.id}.txt`)
  }

  return (
    <div className="card report">
      <div className="report-head">
        <h2>Prijava nadležnima</h2>
        {report && (
          <span className={damage.report_auto ? 'badge report-auto' : 'badge report-manual'}>
            {damage.report_auto ? 'automatski' : 'ručno'}
          </span>
        )}
      </div>

      {report ? (
        <>
          <p className="muted small">
            {damage.report_auto ? 'Sistem je sam napravio prijavu' : 'Prijava napravljena na zahtev'}{' '}
            {formatDateTime(report.created_at)}. Prijava se ne šalje automatski: kopiraj je ili preuzmi.
          </p>
          <pre ref={textRef} className="report-text">{report.text}</pre>
          <div className="report-actions">
            <button type="button" className="button" onClick={copy}>
              {copied ? 'Kopirano ✓' : 'Kopiraj'}
            </button>
            <button type="button" className="button secondary" onClick={save}>
              Preuzmi .txt
            </button>
            <button
              type="button"
              className="button secondary"
              onClick={generate}
              disabled={busy || closed}
              title="Napravi tekst ponovo, sa najnovijim podacima o oštećenju"
            >
              {busy ? 'Pravim…' : 'Generiši ponovo'}
            </button>
          </div>
        </>
      ) : (
        <>
          <p className="muted">
            {closed
              ? 'Za popravljeno ili odbačeno oštećenje se ne pravi prijava.'
              : 'Oštećenje nije prešlo prag za automatsku prijavu. Prijavu možeš da napraviš ručno.'}
          </p>
          {!closed && (
            <div className="report-actions">
              <button type="button" className="button" onClick={generate} disabled={busy}>
                {busy ? 'Pravim…' : 'Generiši prijavu'}
              </button>
            </div>
          )}
        </>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
