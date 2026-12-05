import { NavLink, Outlet } from 'react-router'
import ModeBadge from './ModeBadge'

const NAV_ITEMS = [
  { to: '/', label: 'Mapa', end: true },
  { to: '/trips', label: 'Vožnje', end: false },
  { to: '/detect', label: 'Detekcija', end: false },
  { to: '/record', label: 'Snimanje', end: false },
]

export default function Layout() {
  return (
    <div className="layout">
      <header className="topbar">
        <NavLink to="/" className="brand">
          <img src="/icon.svg" alt="" width={24} height={24} />
          <span className="brand-name">RupAI</span>
          <span className="brand-tagline">putna oštećenja</span>
        </NavLink>
        <nav className="nav">
          {NAV_ITEMS.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <ModeBadge />
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
