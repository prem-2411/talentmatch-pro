import { useState } from 'react'
import { api } from '../lib/api.js'
import { Field, MatchBar, MatchDetail, Modal, ScoreBadge, fmtDate, money, titleCase, useToast } from './ui.jsx'

export function JobCard({ job, onOpen }) {
  const pay = job.salary_min && job.salary_max ? `${money(job.salary_min)}–${money(job.salary_max)}` : null
  return (
    <button onClick={() => onOpen(job)} className="card w-full p-5 text-left transition-shadow hover:shadow-lg focus-visible:shadow-lg">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h3 className="truncate text-lg font-bold">{job.title}</h3>
          <p className="text-sm text-ink-soft">
            {job.company} · {job.is_remote ? 'Remote' : job.location || 'Location flexible'} · {titleCase(job.employment_type)}
            {pay && <> · {pay}</>}
          </p>
        </div>
        {job.match && <ScoreBadge score={job.match.total} />}
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {job.skills.slice(0, 6).map((s) => (
          <span key={s.name} className={`rounded-md px-2 py-0.5 text-xs font-medium ${s.importance === 'required' ? 'bg-pine-light text-pine' : 'bg-mist text-ink-soft'}`}>{s.name}</span>
        ))}
      </div>
      {job.match && (
        <div className="mt-4">
          <MatchBar breakdown={job.match.breakdown} />
          <p className="mt-1.5 text-xs text-ink-mute">{job.match.summary}</p>
        </div>
      )}
      {job.has_applied && <p className="mt-3 text-xs font-semibold text-stage-selected">✓ Applied</p>}
    </button>
  )
}

export function JobModal({ job, onClose, onApplied }) {
  const toast = useToast()
  const [cover, setCover] = useState('')
  const [busy, setBusy] = useState(false)
  const apply = async () => {
    setBusy(true)
    try {
      await api('/api/applications', { method: 'POST', body: { job_id: job.job_id, cover_letter: cover || null } })
      toast('Application submitted')
      onApplied?.()
      onClose()
    } catch (e) { toast(e.message, 'err') } finally { setBusy(false) }
  }
  return (
    <Modal title={job.title} onClose={onClose} wide>
      <p className="-mt-2 mb-4 text-sm text-ink-soft">
        {job.company} · {job.is_remote ? 'Remote' : job.location} · {titleCase(job.employment_type)} · {job.min_experience}+ yrs
        {job.required_education && <> · {titleCase(job.required_education)} degree</>}
        {job.deadline && <> · apply by {fmtDate(job.deadline)}</>}
      </p>
      <div className="grid gap-6 md:grid-cols-5">
        <div className="md:col-span-3">
          <p className="whitespace-pre-line text-sm leading-relaxed">{job.description}</p>
          <p className="label mt-5">Skills</p>
          <div className="flex flex-wrap gap-1.5">
            {job.skills.map((s) => (
              <span key={s.name} className={`rounded-md px-2 py-0.5 text-xs font-medium ${s.importance === 'required' ? 'bg-pine-light text-pine' : 'bg-mist text-ink-soft'}`}>
                {s.name}{s.importance === 'preferred' && ' (nice to have)'}
              </span>
            ))}
          </div>
          {job.certifications.length > 0 && <><p className="label mt-4">Certifications</p><p className="text-sm">{job.certifications.join(', ')}</p></>}
        </div>
        <div className="md:col-span-2">
          {job.match && (
            <div className="rounded-xl bg-mist p-4">
              <div className="mb-3 flex items-center justify-between"><p className="label !mb-0">Your match</p><ScoreBadge score={job.match.total} size="lg" /></div>
              <MatchDetail breakdown={job.match.breakdown} />
            </div>
          )}
        </div>
      </div>
      {job.has_applied ? (
        <p className="mt-6 rounded-lg bg-stage-selected/10 p-3 text-sm font-semibold text-stage-selected">You have already applied to this job.</p>
      ) : (
        <div className="mt-6 border-t border-mist-line pt-4">
          <Field label="Cover letter (optional)">
            <textarea className="input min-h-24" maxLength={5000} value={cover} onChange={(e) => setCover(e.target.value)} placeholder="Why are you a good fit?" />
          </Field>
          <button className="btn-primary mt-3" onClick={apply} disabled={busy}>{busy ? 'Submitting…' : 'Apply now'}</button>
        </div>
      )}
    </Modal>
  )
}
