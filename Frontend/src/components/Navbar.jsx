import { NavLink } from 'react-router-dom'

const LINKS = [
  { to: '/', label: 'Home' },
  { to: '/highlow', label: 'High-Low' },
  { to: '/statsquiz', label: 'Stats Quiz' },
  { to: '/lineup', label: 'Lineup' },
  { to: '/matchevents', label: 'Events' },
  { to: '/tournament', label: 'Tournament' },
  { to: '/transfers', label: 'Transfers' },
  { to: '/playerfinder', label: 'Player Finder' },
]

export default function Navbar() {
  return (
    <nav className="navbar">
      <div className="navbar-content">
        <NavLink to="/" className="navbar-brand">⚽ FootInComp</NavLink>
        <ul className="navbar-links">
          {LINKS.map(({ to, label }) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === '/'}
                className={({ isActive }) => `navbar-link${isActive ? ' active' : ''}`}
              >
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </div>
    </nav>
  )
}
