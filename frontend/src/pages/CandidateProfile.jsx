import { useEffect, useRef, useState } from 'react'
import { api, openPdf } from '../lib/api.js'
import { Empty, ErrorNote, Field, Loading, Modal, PageHeader, fmtDate, titleCase, useAsync, useToast } from '../components/ui.jsx'

function Section({ title, hint, children, action }) {
  return (
    <section className="card p-6">
      <div className="mb-4 flex items-start justify-between gap-3">
        <div><h2 className="text-lg font-bold">{title}</h2>{hint && <p className="text-xs text-ink-mute">{hint}</p>}</div>{action}
      </div>
      {children}
    </section>
  )
}

function Basics({ p, onSaved }) {
  const toast = useToast()
  const [f, setF] = useState({})
  useEffect(() => setF({ headline: p.headline || '', phone: p.phone || '', location: p.location || '', summary: p.summary || '', open_to_relocation: p.open_to_relocation, total_experience_years: p.total_experience_years }), [p])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const save = async (e) => {
    e.preventDefault()
    try {
      const body = { ...f, total_experience_years: Number(f.total_experience_years) || 0 }
      Object.keys(body).forEach((k) => body[k] === '' && (body[k] = null))
      onSaved(await api('/api/candidates/me', { method: 'PUT', body })); toast('Profile saved')
    } catch (err) { toast(err.message, 'err') }
  }
  const hasRoles = p.experience.length > 0
  return (
    <Section title="Basics">
      <form onSubmit={save} className="grid gap-4 sm:grid-cols-2">
        <Field label="Headline"><input className="input" maxLength={200} value={f.headline ?? ''} onChange={set('headline')} placeholder="e.g. Backend engineer, Python & APIs" /></Field>
        <Field label="Phone"><input className="input" value={f.phone ?? ''} onChange={set('phone')} /></Field>
        <Field label="Current location"><input className="input" value={f.location ?? ''} onChange={set('location')} placeholder="City" /></Field>
        <Field label="Total experience (years)" hint={hasRoles ? 'Calculated from your work history below' : 'Add roles below to calculate automatically'}>
          <input className="input" type="number" step="0.5" min="0" max="60" disabled={hasRoles} value={f.total_experience_years ?? 0} onChange={set('total_experience_years')} />
        </Field>
        <div className="sm:col-span-2"><Field label="Summary"><textarea className="input min-h-20" value={f.summary ?? ''} onChange={set('summary')} /></Field></div>
        <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" checked={!!f.open_to_relocation} onChange={set('open_to_relocation')} /> Open to relocation</label>
        <div className="sm:col-span-2"><button className="btn-primary">Save basics</button></div>
      </form>
    </Section>
  )
}

function Skills({ p, onSaved }) {
  const toast = useToast()
  const [name, setName] = useState('')
  const [prof, setProf] = useState(3)
  const catalog = useAsync(() => api('/api/skills', { params: { limit: 200 } }))
  const add = async (e) => {
    e.preventDefault(); if (!name.trim()) return
    try { onSaved(await api('/api/candidates/me/skills', { method: 'POST', body: { name: name.trim(), proficiency: Number(prof) } })); setName('') }
    catch (err) { toast(err.message, 'err') }
  }
  const remove = async (id) => { try { onSaved(await api(`/api/candidates/me/skills/${id}`, { method: 'DELETE' })) } catch (err) { toast(err.message, 'err') } }
  const labels = ['', 'Beginner', 'Basic', 'Working', 'Advanced', 'Expert']
  return (
    <Section title="Skills" hint="Proficiency affects how much credit each skill earns in a match.">
      <form onSubmit={add} className="mb-4 flex flex-wrap gap-2">
        <input className="input max-w-xs" list="skill-list" placeholder="Add a skill…" value={name} onChange={(e) => setName(e.target.value)} aria-label="Skill name" />
        <datalist id="skill-list">{catalog.data?.map((s) => <option key={s.skill_id} value={s.name} />)}</datalist>
        <select className="input w-40" value={prof} onChange={(e) => setProf(e.target.value)} aria-label="Proficiency">
          {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} · {labels[n]}</option>)}
        </select>
        <button className="btn-primary">Add</button>
      </form>
      {p.skills.length === 0 ? <p className="text-sm text-ink-mute">No skills yet. Add some, or upload a resume to extract them.</p> : (
        <div className="flex flex-wrap gap-2">
          {p.skills.map((s) => (
            <span key={s.skill_id} className="inline-flex items-center gap-2 rounded-full bg-pine-light py-1 pl-3 pr-1 text-sm font-medium text-pine">
              {s.name}<span className="text-xs opacity-70">{'●'.repeat(s.proficiency)}{'○'.repeat(5 - s.proficiency)}</span>
              <button onClick={() => remove(s.skill_id)} className="rounded-full px-2 py-0.5 hover:bg-pine/15" aria-label={`Remove ${s.name}`}>✕</button>
            </span>
          ))}
        </div>
      )}
    </Section>
  )
}

function ListSection({ title, hint, items, render, fields, initial, endpoint, idKey, onSaved, addLabel }) {
  const toast = useToast()
  const [adding, setAdding] = useState(false)
  const [f, setF] = useState(initial)
  const save = async (e) => {
    e.preventDefault()
    try {
      const body = { ...f }
      Object.keys(body).forEach((k) => body[k] === '' && (body[k] = null))
      if (body.end_year) body.end_year = Number(body.end_year)
      if (body.year_obtained) body.year_obtained = Number(body.year_obtained)
      onSaved(await api(`/api/candidates/me/${endpoint}`, { method: 'POST', body })); setAdding(false); setF(initial)
    } catch (err) { toast(err.message, 'err') }
  }
  const remove = async (id) => { try { onSaved(await api(`/api/candidates/me/${endpoint}/${id}`, { method: 'DELETE' })) } catch (err) { toast(err.message, 'err') } }
  return (
    <Section title={title} hint={hint} action={<button className="btn-outline" onClick={() => setAdding(true)}>+ {addLabel}</button>}>
      {items.length === 0 ? <p className="text-sm text-ink-mute">Nothing added yet.</p> : (
        <ul className="divide-y divide-mist-deep">
          {items.map((it) => (
            <li key={it[idKey]} className="flex items-start justify-between gap-4 py-3">
              <div className="text-sm">{render(it)}</div>
              <button className="btn-ghost px-2 py-1 text-xs" onClick={() => remove(it[idKey])}>Remove</button>
            </li>
          ))}
        </ul>
      )}
      {adding && (
        <Modal title={addLabel} onClose={() => setAdding(false)}>
          <form onSubmit={save} className="space-y-4">
            {fields(f, (k) => (e) => setF({ ...f, [k]: e.target.value }))}
            <div className="flex gap-2"><button className="btn-primary">Save</button><button type="button" className="btn-ghost" onClick={() => setAdding(false)}>Cancel</button></div>
          </form>
        </Modal>
      )}
    </Section>
  )
}

function ResumeCard({ p, onSaved }) {
  const toast = useToast()
  const input = useRef()
  const [busy, setBusy] = useState(false)
  const [parsed, setParsed] = useState(null)
  const [pick, setPick] = useState({ skills: [], certs: [], edu: [] })
  const upload = async (file) => {
    if (!file) return
    setBusy(true)
    try {
      const form = new FormData(); form.append('file', file)
      const r = await api('/api/candidates/me/resume', { method: 'POST', form })
      setParsed(r); setPick({ skills: r.skills, certs: r.certifications, edu: r.education.map((_, i) => i) })
      onSaved({ ...p, has_resume: true })
    } catch (e) { toast(e.message, 'err') } finally { setBusy(false); input.current.value = '' }
  }
  const toggle = (key, v) => setPick((s) => ({ ...s, [key]: s[key].includes(v) ? s[key].filter((x) => x !== v) : [...s[key], v] }))
  const confirm = async () => {
    try {
      const body = { skills: pick.skills, certifications: pick.certs, education: pick.edu.map((i) => parsed.education[i]).map((e) => ({ degree_level: e.degree_level, field_of_study: e.field_of_study, end_year: e.end_year })),
        experience_years: parsed.experience_years || null, phone: parsed.phone }
      onSaved(await api('/api/candidates/me/resume/confirm', { method: 'POST', body })); setParsed(null); toast('Profile updated from your resume')
    } catch (e) { toast(e.message, 'err') }
  }
  const Chip = ({ on, children, onClick }) => (
    <button type="button" onClick={onClick} aria-pressed={on} className={`rounded-full px-3 py-1 text-sm font-medium ${on ? 'bg-pine text-white' : 'bg-mist-deep text-ink-soft line-through'}`}>{children}</button>
  )
  return (
    <Section title="Resume" hint="Upload a text-based PDF. We extract skills, education and experience for you to review before anything is saved.">
      <div className="flex flex-wrap items-center gap-3">
        <input ref={input} type="file" accept="application/pdf" hidden onChange={(e) => upload(e.target.files[0])} />
        <button className="btn-primary" disabled={busy} onClick={() => input.current.click()}>{busy ? 'Reading…' : p.has_resume ? 'Replace resume' : 'Upload resume (PDF)'}</button>
        {p.has_resume && <button className="btn-outline" onClick={() => openPdf('/api/candidates/me/resume/download').catch((e) => toast(e.message, 'err'))}>View current resume</button>}
      </div>
      {parsed && (
        <Modal title="Review extracted details" onClose={() => setParsed(null)} wide>
          <p className="mb-4 text-sm text-ink-soft">Tap to deselect anything that looks wrong. Only selected items are added to your profile.</p>
          <p className="label">Skills found ({parsed.skills.length})</p>
          <div className="mb-4 flex flex-wrap gap-2">{parsed.skills.length ? parsed.skills.map((s) => <Chip key={s} on={pick.skills.includes(s)} onClick={() => toggle('skills', s)}>{s}</Chip>) : <span className="text-sm text-ink-mute">None recognised</span>}</div>
          <p className="label">Education</p>
          <div className="mb-4 flex flex-wrap gap-2">{parsed.education.length ? parsed.education.map((e, i) => <Chip key={i} on={pick.edu.includes(i)} onClick={() => toggle('edu', i)}>{titleCase(e.degree_level)}{e.field_of_study && ` · ${e.field_of_study}`}{e.end_year && ` · ${e.end_year}`}</Chip>) : <span className="text-sm text-ink-mute">None recognised</span>}</div>
          <p className="label">Certifications</p>
          <div className="mb-4 flex flex-wrap gap-2">{parsed.certifications.length ? parsed.certifications.map((c) => <Chip key={c} on={pick.certs.includes(c)} onClick={() => toggle('certs', c)}>{c}</Chip>) : <span className="text-sm text-ink-mute">None found</span>}</div>
          <p className="mb-5 text-sm text-ink-soft">Estimated experience: <b>{parsed.experience_years} years</b>{p.experience.length > 0 && ' (your listed roles take priority)'}</p>
          <div className="flex gap-2"><button className="btn-primary" onClick={confirm}>Add to my profile</button><button className="btn-ghost" onClick={() => setParsed(null)}>Discard</button></div>
        </Modal>
      )}
    </Section>
  )
}

export default function CandidateProfile() {
  const { data, loading, error } = useAsync(() => api('/api/candidates/me'))
  const [p, setP] = useState(null)
  useEffect(() => { if (data) setP(data) }, [data])
  if (loading && !p) return <Loading />
  if (error) return <ErrorNote message={error} />
  if (!p) return null
  const done = [p.headline, p.location, p.skills.length, p.education.length, p.experience.length || p.total_experience_years, p.has_resume].filter(Boolean).length
  return (
    <>
      <PageHeader title="My profile" subtitle={`${p.full_name} · ${p.email}`}
        actions={<div className="card px-4 py-2 text-sm"><span className="font-display text-xl font-bold">{Math.round((done / 6) * 100)}%</span> <span className="text-ink-mute">complete</span></div>} />
      <div className="space-y-5">
        <ResumeCard p={p} onSaved={setP} />
        <Basics p={p} onSaved={setP} />
        <Skills p={p} onSaved={setP} />
        <ListSection title="Education" items={p.education} idKey="education_id" endpoint="education" addLabel="Add education" onSaved={setP}
          initial={{ degree_level: 'bachelor', field_of_study: '', institution: '', end_year: '' }}
          render={(e) => <><p className="font-semibold">{titleCase(e.degree_level)}{e.field_of_study && ` in ${e.field_of_study}`}</p><p className="text-ink-soft">{[e.institution, e.end_year].filter(Boolean).join(' · ')}</p></>}
          fields={(f, set) => (<>
            <Field label="Degree level"><select className="input" value={f.degree_level} onChange={set('degree_level')}>
              {['high_school', 'diploma', 'bachelor', 'master', 'doctorate'].map((d) => <option key={d} value={d}>{titleCase(d)}</option>)}</select></Field>
            <Field label="Field of study"><input className="input" value={f.field_of_study} onChange={set('field_of_study')} /></Field>
            <Field label="Institution"><input className="input" value={f.institution} onChange={set('institution')} /></Field>
            <Field label="Graduation year"><input className="input" type="number" min="1950" max="2100" value={f.end_year} onChange={set('end_year')} /></Field></>)} />
        <ListSection title="Work experience" hint="Total experience is calculated from these roles." items={p.experience} idKey="experience_id" endpoint="experience" addLabel="Add role" onSaved={setP}
          initial={{ title: '', company: '', start_date: '', end_date: '', description: '' }}
          render={(x) => <><p className="font-semibold">{x.title} · {x.company}</p><p className="text-ink-soft">{fmtDate(x.start_date)} – {x.end_date ? fmtDate(x.end_date) : 'Present'}</p>{x.description && <p className="mt-1 text-ink-soft">{x.description}</p>}</>}
          fields={(f, set) => (<>
            <Field label="Job title"><input className="input" required value={f.title} onChange={set('title')} /></Field>
            <Field label="Company"><input className="input" required value={f.company} onChange={set('company')} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Start date"><input className="input" type="date" required value={f.start_date} onChange={set('start_date')} /></Field>
              <Field label="End date" hint="Leave empty if current"><input className="input" type="date" value={f.end_date} onChange={set('end_date')} /></Field></div>
            <Field label="Description"><textarea className="input" value={f.description} onChange={set('description')} /></Field></>)} />
        <ListSection title="Certifications" items={p.certifications} idKey="certification_id" endpoint="certifications" addLabel="Add certification" onSaved={setP}
          initial={{ name: '', issuer: '', year_obtained: '' }}
          render={(c) => <><p className="font-semibold">{c.name}</p><p className="text-ink-soft">{[c.issuer, c.year_obtained].filter(Boolean).join(' · ')}</p></>}
          fields={(f, set) => (<>
            <Field label="Name"><input className="input" required value={f.name} onChange={set('name')} /></Field>
            <Field label="Issuer"><input className="input" value={f.issuer} onChange={set('issuer')} /></Field>
            <Field label="Year"><input className="input" type="number" value={f.year_obtained} onChange={set('year_obtained')} /></Field></>)} />
      </div>
    </>
  )
}
