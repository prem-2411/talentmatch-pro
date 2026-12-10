import { createContext, useCallback, useContext, useEffect, useState } from 'react'

/* ---------- toasts ---------- */
const ToastCtx = createContext(() => {})
export const useToast = () => useContext(ToastCtx)
export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = useCallback((text, kind = 'ok') => {
    const id = Math.random()
    setItems((s) => [...s, { id, text, kind }])
    setTimeout(() => setItems((s) => s.filter((i) => i.id !== id)), 4500)
  }, [])
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className={`rounded-xl px-4 py-3 text-sm font-medium text-white shadow-lg ${t.kind === 'err' ? 'bg-stage-rejected' : 'bg-ink'}`}>
            {t.text}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}

/* ---------- data loading ---------- */
export function useAsync(fn, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true })
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let alive = true
    setState((s) => ({ ...s, loading: true, error: null }))
    fn().then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((error) => alive && setState({ data: null, error: error.message, loading: false }))
    return () => { alive = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])
  return { ...state, reload: () => setTick((t) => t + 1) }
}

export function Loading({ label = 'Loading…' }) {
  return (
    <div className="flex items-center gap-3 p-8 text-sm text-ink-mute">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-pine border-t-transparent" />
      {label}
    </div>
  )
}
export const ErrorNote = ({ message }) => (
  <div className="rounded-xl border border-stage-rejected/30 bg-stage-rejected/5 p-4 text-sm text-stage-rejected">{message}</div>
)
export const Empty = ({ title, hint, children }) => (
  <div className="rounded-2xl border border-dashed border-mist-line bg-white/60 p-10 text-center">
    <p className="font-display text-lg font-medium">{title}</p>
    {hint && <p className="mx-auto mt-1 max-w-sm text-sm text-ink-mute">{hint}</p>}
    {children && <div className="mt-4">{children}</div>}
  </div>
)

/* ---------- layout bits ---------- */
export const PageHeader = ({ title, subtitle, actions }) => (
  <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 className="text-3xl font-bold">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-ink-soft">{subtitle}</p>}
    </div>
    <div className="flex gap-2">{actions}</div>
  </div>
)

export function Field({ label, children, hint }) {
  return (
    <label className="block">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-ink-mute">{hint}</span>}
    </label>
  )
}

export function Modal({ title, onClose, children, wide }) {
  useEffect(() => {
    const h = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [onClose])
  return (
    <div className="fixed inset-0 z-40 flex items-start justify-center overflow-y-auto bg-ink/50 p-4 pt-16" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div role="dialog" aria-modal="true" aria-label={title} className={`card w-full ${wide ? 'max-w-3xl' : 'max-w-lg'} p-6`}>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-bold">{title}</h2>
          <button className="btn-ghost -mr-2 px-2 py-1" onClick={onClose} aria-label="Close">✕</button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="mb-5 flex gap-1 border-b border-mist-line" role="tablist">
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
          className={`-mb-px border-b-2 px-4 py-2 text-sm font-semibold transition-colors ${value === t.id ? 'border-pine text-pine' : 'border-transparent text-ink-mute hover:text-ink'}`}>
          {t.label}
        </button>
      ))}
    </div>
  )
}

export const Stat = ({ label, value, sub }) => (
  <div className="card p-5">
    <p className="label !mb-2">{label}</p>
    <p className="font-display text-4xl font-bold leading-none">{value ?? '—'}</p>
    {sub && <p className="mt-2 text-xs text-ink-mute">{sub}</p>}
  </div>
)

/* ---------- status ---------- */
const STAGE_LABEL = { applied: 'Applied', shortlisted: 'Shortlisted', interview: 'Interview', selected: 'Selected', rejected: 'Rejected' }
export const STAGES = ['applied', 'shortlisted', 'interview', 'selected', 'rejected']
export function StageBadge({ status }) {
  const c = `bg-stage-${status}`
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-mist px-2.5 py-1 text-xs font-semibold text-ink-soft">
      <span className={`h-2 w-2 rounded-full ${c}`} style={{ backgroundColor: { applied: '#6F8089', shortlisted: '#2F6FBF', interview: '#7A4FB5', selected: '#2E8B57', rejected: '#C4524A' }[status] }} />
      {STAGE_LABEL[status] || status}
    </span>
  )
}

/* Progress track for a candidate: shows how far along the pipeline an application is. */
export function StageTrack({ status }) {
  const steps = ['applied', 'shortlisted', 'interview', 'selected']
  const rejected = status === 'rejected'
  const idx = steps.indexOf(status)
  return (
    <div className="flex items-center gap-1" aria-label={`Stage: ${STAGE_LABEL[status]}`}>
      {steps.map((s, i) => (
        <div key={s} className="flex flex-1 flex-col gap-1">
          <div className={`h-1.5 rounded-full ${rejected ? (i === 0 ? 'bg-stage-rejected' : 'bg-mist-deep') : i <= idx ? 'bg-pine' : 'bg-mist-deep'}`} />
          <span className={`text-[10px] font-semibold uppercase tracking-wide ${!rejected && i === idx ? 'text-pine' : 'text-ink-mute'}`}>{STAGE_LABEL[s]}</span>
        </div>
      ))}
      {rejected && <span className="ml-2 rounded bg-stage-rejected/10 px-2 py-0.5 text-[10px] font-bold uppercase text-stage-rejected">Closed</span>}
    </div>
  )
}

/* ---------- the signature element: explainable match bar ----------
   Each segment's WIDTH is the component's weight; its FILL is how much of that weight the candidate earned. */
const COMP = [
  ['skills', 'Skills', '#0E5C63'], ['experience', 'Experience', '#2F6FBF'], ['education', 'Education', '#7A4FB5'],
  ['certifications', 'Certs', '#E3A02E'], ['location', 'Location', '#C4524A'],
]
export function MatchBar({ breakdown, height = 10 }) {
  if (!breakdown) return null
  return (
    <div className="flex w-full gap-[3px]" role="img" aria-label="Match score breakdown">
      {COMP.map(([key, label, color]) => {
        const c = breakdown[key]; if (!c) return null
        return (
          <div key={key} style={{ width: `${c.weight}%` }} title={`${label}: ${c.score}% (${c.detail})`}
            className="overflow-hidden rounded-full bg-mist-deep" >
            <div style={{ width: `${c.score}%`, height, backgroundColor: color }} className="rounded-full transition-all" />
          </div>
        )
      })}
    </div>
  )
}

export function MatchDetail({ breakdown }) {
  if (!breakdown) return null
  return (
    <div className="space-y-2.5">
      {COMP.map(([key, label, color]) => {
        const c = breakdown[key]; if (!c) return null
        return (
          <div key={key}>
            <div className="mb-1 flex items-baseline justify-between text-xs">
              <span className="flex items-center gap-1.5 font-semibold"><i className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: color }} />{label}
                <span className="font-normal text-ink-mute">· weight {c.weight}%</span></span>
              <span className="font-semibold">{c.score}%</span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-mist-deep"><div style={{ width: `${c.score}%`, backgroundColor: color }} className="h-full rounded-full" /></div>
            <p className="mt-1 text-xs text-ink-soft">
              {c.detail}
              {c.missing?.length > 0 && <span className="text-stage-rejected"> · missing: {c.missing.join(', ')}</span>}
              {c.missing_preferred?.length > 0 && <span className="text-ink-mute"> · nice to have: {c.missing_preferred.join(', ')}</span>}
            </p>
          </div>
        )
      })}
    </div>
  )
}

export function ScoreBadge({ score, size = 'md' }) {
  const tone = score >= 75 ? 'bg-stage-selected/12 text-stage-selected' : score >= 55 ? 'bg-pine-light text-pine' : score >= 35 ? 'bg-amber-light text-[#8A5A00]' : 'bg-stage-rejected/10 text-stage-rejected'
  return (
    <span className={`inline-flex items-baseline gap-0.5 rounded-lg font-display font-bold ${tone} ${size === 'lg' ? 'px-3 py-1.5 text-2xl' : 'px-2 py-1 text-base'}`}>
      {Math.round(score)}<span className="text-[0.55em] font-semibold opacity-70">%</span>
    </span>
  )
}

export const fmtDate = (d) => (d ? new Date(d).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '—')
export const fmtDateTime = (d) => (d ? new Date(d).toLocaleString(undefined, { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : '—')
export const money = (n) => (n ? `₹${(n / 100000).toFixed(n % 100000 ? 1 : 0)}L` : null)
export const titleCase = (s) => (s || '').replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
