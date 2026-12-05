import type { ReactNode } from 'react'

interface Props {
  title: string
  children: ReactNode
}

/** Simple page shell used until a page gets its real content. */
export default function Placeholder({ title, children }: Props) {
  return (
    <section className="page">
      <h1>{title}</h1>
      <p className="muted">{children}</p>
    </section>
  )
}
