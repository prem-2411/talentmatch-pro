import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api.js'
import { Empty, ErrorNote, Field, Loading, Modal, PageHeader, fmtDate, titleCase, useAsync, useToast } from '../components/ui.jsx'

const BLANK = { title: '', description: '', location: '', is_remote: false, employment_type: 'full_time', min_experience: 0, max_experience: '', required_education: '',
  salary_min: '', salary_max: '', status: 'open', deadline: '', skills: [], certifications: '' }

export function JobForm({ job, onClose, onSaved }) {
  const toast = useToast()
  const [f, setF] = useState(job ? { ...BLANK, ...job, max_experience: job.max_experience ?? '', required_education: job.required_education ?? '', salary_min: job.salary_min ?? '', salary_max: job.salary_max ?? '', deadline: job.deadline ?? '', location: job.location ?? '', certifications: job.certifications.join(', ') } : BLANK)
  const [skill, setSkill] = useState('')
  const [imp, setImp] = useState('required')
  const catalog = useAsync(() => api('/api/skills', { params: { limit: 200 } }))
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const addSkill = () => {
    const n = skill.trim(); if (!n || f.skills.some((s) => s.name.toLowerCase() === n.toLowerCase())) return setSkill('')
    setF({ ...f, skills: [...f.skills, { name: n, importance: imp }] }); setSkill('')
  }
  const save = async (e) => {
    e.preventDefault()
    const num = (v) => (v === '' || v == null ? null : Number(v))
    const body = { title: f.title, description: f.description, location: f.location || null, is_remote: f.is_remote, employment_type: f.employment_type,
      min_experience: Number(f.min_experience) || 0, max_experience: num(f.max_experience), required_education: f.required_education || null,
      salary_min: num(f.salary_min), salary_max: num(f.salary_max), status: f.status, deadline: f.deadline || null, skills: f.skills,
      certifications: f.certifications.split(',').map((c) => c.trim()).filter(Boolean) }
    try {
      const saved = await api(job ? `/api/jobs/${job.job_id}` : '/api/jobs', { method: job ? 'PUT' : 'POST', body })
      toast(job ? 'Job updated' : 'Job posted'); onSaved(saved)
    } catch (err) { toast(err.message, 'err') }
  }
  return (
    <Modal title={job ? 'Edit job' : 'Post a job'} onClose={onClose} wide>
      <form onSubmit={save} className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Field label="Title"><input className="input" required minLength={3} value={f.title} onChange={set('title')} /></Field></div>
        <div className="sm:col-span-2"><Field label="Description"><textarea className="input min-h-28" required minLength={10} value={f.description} onChange={set('description')} /></Field></div>
        <Field label="Location"><input className="input" value={f.location} onChange={set('location')} placeholder="City" /></Field>
        <label className="flex items-center gap-2 self-end pb-2 text-sm"><input type="checkbox" checked={f.is_remote} onChange={set('is_remote')} /> Remote role</label>
        <Field label="Employment type"><select className="input" value={f.employment_type} onChange={set('employment_type')}>
          {['full_time', 'part_time', 'contract', 'internship'].map((t) => <option key={t} value={t}>{titleCase(t)}</option>)}</select></Field>
        <Field label="Minimum education"><select className="input" value={f.required_education} onChange={set('required_education')}>
          <option value="">No requirement</option>{['high_school', 'diploma', 'bachelor', 'master', 'doctorate'].map((t) => <option key={t} value={t}>{titleCase(t)}</option>)}</select></Field>
        <Field label="Min experience (yrs)"><input className="input" type="number" min="0" step="0.5" value={f.min_experience} onChange={set('min_experience')} /></Field>
        <Field label="Max experience (yrs)" hint="Optional target range"><input className="input" type="number" min="0" step="0.5" value={f.max_experience} onChange={set('max_experience')} /></Field>
        <Field label="Salary min (₹/yr)"><input className="input" type="number" min="0" value={f.salary_min} onChange={set('salary_min')} /></Field>
        <Field label="Salary max (₹/yr)"><input className="input" type="number" min="0" value={f.salary_max} onChange={set('salary_max')} /></Field>
        <Field label="Application deadline"><input className="input" type="date" value={f.deadline} onChange={set('deadline')} /></Field>
        <Field label="Status"><select className="input" value={f.status} onChange={set('status')}>
          <option value="open">Open</option><option value="draft">Draft</option><option value="closed">Closed</option></select></Field>
        <div className="sm:col-span-2">
          <span className="label">Skills</span>
          <div className="mb-2 flex flex-wrap gap-2">
            <input className="input max-w-xs" list="job-skills" placeholder="Add a skill" value={skill} onChange={(e) => setSkill(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addSkill())} />
            <datalist id="job-skills">{catalog.data?.map((s) => <option key={s.skill_id} value={s.name} />)}</datalist>
            <select className="input w-36" value={imp} onChange={(e) => setImp(e.target.value)}><option value="required">Required</option><option value="preferred">Nice to have</option></select>
            <button type="button" className="btn-outline" onClick={addSkill}>Add</button>
          </div>
          <div className="flex flex-wrap gap-2">
            {f.skills.map((s) => (
              <span key={s.name} className={`inline-flex items-center gap-1 rounded-full py-1 pl-3 pr-1 text-sm font-medium ${s.importance === 'required' ? 'bg-pine-light text-pine' : 'bg-mist-deep text-ink-soft'}`}>
                {s.name}{s.importance === 'preferred' && ' (nice to have)'}
                <button type="button" className="rounded-full px-2 hover:bg-ink/10" aria-label={`Remove ${s.name}`} onClick={() => setF({ ...f, skills: f.skills.filter((x) => x.name !== s.name) })}>✕</button>
              </span>
            ))}
          </div>
        </div>
        <div className="sm:col-span-2"><Field label="Required certifications" hint="Comma separated, e.g. AWS Certified Solutions Architect"><input className="input" value={f.certifications} onChange={set('certifications')} /></Field></div>
        <div className="flex gap-2 sm:col-span-2"><button className="btn-primary">{job ? 'Save changes' : 'Post job'}</button><button type="button" className="btn-ghost" onClick={onClose}>Cancel</button></div>
      </form>
    </Modal>
  )
}

export default function RecruiterJobs() {
  const toast = useToast()
  const { data, loading, error, reload } = useAsync(() => api('/api/jobs/mine'))
  const [form, setForm] = useState(null)
  const close = async (j) => {
    if (!window.confirm(`Close "${j.title}"? Candidates will no longer be able to apply.`)) return
    try { await api(`/api/jobs/${j.job_id}`, { method: 'DELETE' }); toast('Job closed'); reload() } catch (e) { toast(e.message, 'err') }
  }
  const statusDot = { open: 'bg-stage-selected', draft: 'bg-amber', closed: 'bg-ink-mute' }
  return (
    <>
      <PageHeader title="My jobs" subtitle="Post roles and review ranked applicants." actions={<button className="btn-primary" onClick={() => setForm('new')}>+ Post a job</button>} />
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data?.length === 0 && <Empty title="No jobs posted yet" hint="Post your first role and candidates will be matched automatically."><button className="btn-primary" onClick={() => setForm('new')}>Post a job</button></Empty>}
      <div className="space-y-3">
        {data?.map((j) => (
          <div key={j.job_id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
            <div className="min-w-0">
              <div className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-full ${statusDot[j.status]}`} /><h3 className="truncate text-lg font-bold">{j.title}</h3></div>
              <p className="text-sm text-ink-soft">{j.is_remote ? 'Remote' : j.location} · {titleCase(j.employment_type)} · posted {fmtDate(j.posted_at)}{j.deadline && ` · closes ${fmtDate(j.deadline)}`}</p>
            </div>
            <div className="flex items-center gap-3">
              <div className="text-right"><p className="font-display text-2xl font-bold leading-none">{j.applicant_count}</p><p className="text-xs text-ink-mute">applicants</p></div>
              <Link className="btn-primary" to={`/recruiter/jobs/${j.job_id}`}>Review</Link>
              <button className="btn-outline" onClick={() => setForm(j)}>Edit</button>
              {j.status !== 'closed' && <button className="btn-ghost" onClick={() => close(j)}>Close</button>}
            </div>
          </div>
        ))}
      </div>
      {form && <JobForm job={form === 'new' ? null : form} onClose={() => setForm(null)} onSaved={() => { setForm(null); reload() }} />}
    </>
  )
}
