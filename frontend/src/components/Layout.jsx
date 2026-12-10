import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth.jsx'

const NAV = {
  candidate: [['/candidate', 'Recommended', true], ['/candidate/jobs', 'Browse jobs'], ['/candidate/applications', 'My applications'], ['/candidate/profile', 'My profile']],
  recruiter: [['/recruiter', 'Dashboard', true], ['/recruiter/jobs', 'My jobs'], ['/recruiter/interviews', 'Interviews'], ['/recruiter/analytics', 'Analytics']],
  admin: [['/admin', 'Overview', true], ['/admin/users', 'Users'], ['/admin/analytics', 'Analytics'], ['/admin/audit', 'Audit log']],
}

export default function Layout() {
  const { user, logout } = useAuth()
  const nav = useNavigate()
  const items = NAV[user.role_name] || []
  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="flex shrink-0 flex-col bg-ink text-white md:sticky md:top-0 md:h-screen md:w-64">
        <div className="flex items-center gap-3 px-6 py-5">
          <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden><rect width="32" height="32" rx="8" fill="#E3A02E" /><path d="M9 11h14M9 16h9M9 21h5" stroke="#10242B" strokeWidth="3" strokeLinecap="round" /></svg>
          <span className="font-display text-lg font-bold leading-tight">TalentMatch<span className="text-amber"> Pro</span></span>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-1 md:flex-col md:overflow-visible">
          {items.map(([to, label, end]) => (
            <NavLink key={to} to={to} end={end}
              className={({ isActive }) => `whitespace-nowrap rounded-lg px-3 py-2 text-sm font-semibold transition-colors ${isActive ? 'bg-white/12 text-white' : 'text-white/65 hover:bg-white/8 hover:text-white'}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-white/10 p-4">
          <p className="truncate text-sm font-semibold">{user.full_name}</p>
          <p className="mb-3 text-xs capitalize text-white/55">{user.role_name}</p>
          <button className="btn w-full bg-white/10 text-white hover:bg-white/20" onClick={() => { logout(); nav('/login') }}>Sign out</button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-5 md:p-10"><div className="mx-auto max-w-6xl"><Outlet /></div></main>
    </div>
  )
}
