import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { homeFor, useAuth } from '../lib/auth.jsx'
import { Field } from '../components/ui.jsx'

function Shell({ title, subtitle, children }) {
  return (
    <div className="grid min-h-screen md:grid-cols-2">
      <div className="hidden flex-col justify-between bg-ink p-12 text-white md:flex">
        <div className="flex items-center gap-3">
          <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden><rect width="32" height="32" rx="8" fill="#E3A02E" /><path d="M9 11h14M9 16h9M9 21h5" stroke="#10242B" strokeWidth="3" strokeLinecap="round" /></svg>
          <span className="font-display text-xl font-bold">TalentMatch<span className="text-amber"> Pro</span></span>
        </div>
        <div>
          <h2 className="font-display text-5xl font-bold leading-[1.05]">Hiring you can<br />actually <span className="text-amber">explain.</span></h2>
          <p className="mt-5 max-w-md text-white/70">Every candidate-job match is scored across skills, experience, education, certifications and location, so you always see why someone ranks where they do.</p>
          <div className="mt-8 max-w-md">
            <div className="flex gap-[3px]">
              {[['40', '#0E5C63', 100], ['25', '#2F6FBF', 80], ['15', '#7A4FB5', 100], ['10', '#E3A02E', 0], ['10', '#C4524A', 100]].map(([w, c, f], i) => (
                <div key={i} style={{ width: `${w}%` }} className="overflow-hidden rounded-full bg-white/15"><div style={{ width: `${f}%`, backgroundColor: c }} className="h-3 rounded-full" /></div>
              ))}
            </div>
            <p className="mt-2 text-xs text-white/50">Segment width = weight. Fill = how much of it the candidate earned.</p>
          </div>
        </div>
        <p className="text-xs text-white/40">Candidates · Recruiters · Administrators</p>
      </div>
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <h1 className="text-3xl font-bold">{title}</h1>
          <p className="mb-6 mt-1 text-sm text-ink-soft">{subtitle}</p>
          {children}
        </div>
      </div>
    </div>
  )
}

const DEMO = [
  ['Candidate', 'asha.verma@talentmatch.demo'], ['Recruiter', 'priya.recruiter@talentmatch.demo'], ['Admin', 'admin@talentmatch.demo'],
]

export function Login() {
  const { user, login } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (user) return <Navigate to={homeFor(user.role_name)} replace />
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try { const u = await login(email, password); nav(homeFor(u.role_name)) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <Shell title="Welcome back" subtitle="Sign in to continue.">
      <form onSubmit={submit} className="space-y-4">
        <Field label="Email"><input className="input" type="email" required autoFocus value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
        <Field label="Password"><input className="input" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
        {error && <p className="text-sm font-medium text-stage-rejected" role="alert">{error}</p>}
        <button className="btn-primary w-full" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
      <p className="mt-5 text-sm text-ink-soft">New here? <Link className="font-semibold text-pine underline" to="/register">Create an account</Link></p>
      <div className="mt-8 rounded-xl border border-dashed border-mist-line p-4">
        <p className="label">Demo accounts (password: Password@123)</p>
        <div className="flex flex-wrap gap-2">
          {DEMO.map(([label, mail]) => (
            <button key={mail} type="button" className="btn-outline px-3 py-1.5 text-xs" onClick={() => { setEmail(mail); setPassword('Password@123') }}>{label}</button>
          ))}
        </div>
      </div>
    </Shell>
  )
}

export function Register() {
  const { user, register } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ full_name: '', email: '', password: '', role: 'candidate', company_name: '', job_title: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (user) return <Navigate to={homeFor(user.role_name)} replace />
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try {
      const body = { ...f, company_name: f.role === 'recruiter' ? f.company_name : null, job_title: f.role === 'recruiter' ? f.job_title || null : null }
      const u = await register(body); nav(homeFor(u.role_name))
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <Shell title="Create your account" subtitle="Join as a candidate or a recruiter.">
      <div className="mb-4 grid grid-cols-2 gap-2 rounded-xl bg-mist-deep p-1" role="radiogroup" aria-label="Account type">
        {['candidate', 'recruiter'].map((r) => (
          <button key={r} type="button" role="radio" aria-checked={f.role === r} onClick={() => setF({ ...f, role: r })}
            className={`rounded-lg py-2 text-sm font-semibold capitalize transition-colors ${f.role === r ? 'bg-white shadow-card' : 'text-ink-mute'}`}>{r}</button>
        ))}
      </div>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Full name"><input className="input" required minLength={2} value={f.full_name} onChange={set('full_name')} /></Field>
        <Field label="Email"><input className="input" type="email" required value={f.email} onChange={set('email')} /></Field>
        <Field label="Password" hint="At least 8 characters"><input className="input" type="password" required minLength={8} maxLength={72} value={f.password} onChange={set('password')} /></Field>
        {f.role === 'recruiter' && (
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Company"><input className="input" required value={f.company_name} onChange={set('company_name')} /></Field>
            <Field label="Your title"><input className="input" value={f.job_title} onChange={set('job_title')} /></Field>
          </div>
        )}
        {error && <p className="text-sm font-medium text-stage-rejected" role="alert">{error}</p>}
        <button className="btn-primary w-full" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</button>
      </form>
      <p className="mt-5 text-sm text-ink-soft">Already registered? <Link className="font-semibold text-pine underline" to="/login">Sign in</Link></p>
    </Shell>
  )
}
