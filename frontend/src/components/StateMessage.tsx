import type { ReactNode } from 'react'
import { Link } from 'react-router'

interface Props {
  title: string
  tone?: 'empty' | 'error'
  children?: ReactNode
  /** Buttons or links shown under the text. */
  actions?: ReactNode
}

/** Empty state or error: what happened and what to do next. */
export default function StateMessage({ title, tone = 'empty', children, actions }: Props) {
  return (
    <div className={`state state-${tone}`} role={tone === 'error' ? 'alert' : undefined}>
      <strong className="state-title">{title}</strong>
      {children && <div className="state-text">{children}</div>}
      {actions && <div className="state-actions">{actions}</div>}
    </div>
  )
}

interface LoadErrorProps {
  /** e.g. "Oštećenje" -> "Oštećenje ne postoji" */
  what: string
  error: string
  status: number | null
  onRetry: () => void
  back?: { to: string; label: string }
}

/** A page that failed to load: 404 means it does not exist, anything else can be retried. */
export function LoadError({ what, error, status, onRetry, back }: LoadErrorProps) {
  const backLink = back && (
    <Link to={back.to} className="button secondary">
      {back.label}
    </Link>
  )
  if (status === 404) {
    return (
      <StateMessage title={`${what} ne postoji`} actions={backLink}>
        Link je pogrešan ili je baza u međuvremenu ponovo napunjena.
      </StateMessage>
    )
  }
  return (
    <StateMessage
      tone="error"
      title="Podaci nisu učitani"
      actions={
        <>
          <button type="button" className="button" onClick={onRetry}>
            Pokušaj ponovo
          </button>
          {backLink}
        </>
      }
    >
      {error}
    </StateMessage>
  )
}
