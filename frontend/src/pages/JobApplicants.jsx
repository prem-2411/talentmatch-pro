import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, openPdf } from '../lib/api.js'
import { Empty, ErrorNote, Field, Loading, MatchBar, MatchDetail, Modal, PageHeader, STAGES, ScoreBadge, StageBadge, Tabs, fmtDateTime, titleCase, useAsync, useToast } from '../components/ui.jsx'

export function CandidateModal({ id, onClose }) {
  const toast = useToast()
  const { data: p, loading, error } = useAsync(() => api(`/api/candidates/${id}`), [id])
  return (
    <Modal title={p ? p.full_name : 'Candidate'} onClose={onClose} wide>
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {p && (
        <div className="space-y-5 text-sm">
          <div>
            <p className="font-semibold">{p.headline || 'No headline'}</p>
            <p className="text-ink-soft">{[p.location, `${p.total_experience_years} yrs experience`, p.email, p.phone].filter(Boolean).join(' · ')}{p.open_to_relocation && ' · open to relocation'}</p>
            {p.summary && <p className="mt-2">{p.summary}</p>}
          </div>
          <div><p className="label">Skills</p><div className="flex flex-wrap gap-1.5">
            {p.skills.map((s) => <span key={s.skill_id} className="rounded-md bg-pine-light px-2 py-0.5 text-xs font-medium text-pine">{s.name} <span className="opacity-60">{s.proficiency}/5</span></span>)}
            {!p.skills.length && <span className="text-ink-mute">None listed</span>}</div></div>
          <div className="grid gap-5 sm:grid-cols-3">
            <div><p className="label">Education</p>{p.education.map((e) => <p key={e.education_id}>{titleCase(e.degree_level)}{e.field_of_study && `, ${e.field_of_study}`}<span className="text-ink-mute"> {e.end_year}</span></p>)}{!p.education.length && <span className="text-ink-mute">None listed</span>}</div>
            <div><p className="label">Experience</p>{p.experience.map((x) => <p key={x.experience_id}>{x.title}, {x.company}</p>)}{!p.experience.length && <span className="text-ink-mute">None listed</span>}</div>
            <div><p className="label">Certifications</p>{p.certifications.map((c) => <p key={c.certification_id}>{c.name}</p>)}{!p.certifications.length && <span className="text-ink-mute">None listed</span>}</div>
          </div>
          {p.has_resume && <button className="btn-outline" onClick={() => openPdf(`/api/candidates/${p.candidate_id}/resume`).catch((e) => toast(e.message, 'err'))}>Open resume (PDF)</button>}
        </div>
      )}
    </Modal>
  )
}

function ScheduleModal({ app, onClose, onDone }) {
  const toast = useToast()
  const soon = new Date(Date.now() + 86400000); soon.setMinutes(0, 0, 0)
  const toLocal = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
  const [f, setF] = useState({ scheduled_at: toLocal(soon), duration_minutes: 45, mode: 'online', location_or_link: '' })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault()
    try {
      await api('/api/interviews', { method: 'POST', body: { application_id: app.application_id, scheduled_at: f.scheduled_at, duration_minutes: Number(f.duration_minutes), mode: f.mode, location_or_link: f.location_or_link || null } })
      toast('Interview scheduled'); onDone()
    } catch (err) { toast(err.message, 'err') }
  }
  return (
    <Modal title={`Interview · ${app.candidate_name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Date & time"><input className="input" type="datetime-local" required value={f.scheduled_at} onChange={set('scheduled_at')} /></Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Duration (min)"><input className="input" type="number" min="10" max="480" step="5" value={f.duration_minutes} onChange={set('duration_minutes')} /></Field>
          <Field label="Mode"><select className="input" value={f.mode} onChange={set('mode')}><option value="online">Online</option><option value="onsite">Onsite</option><option value="phone">Phone</option></select></Field>
        </div>
        <Field label="Meeting link or location"><input className="input" value={f.location_or_link} onChange={set('location_or_link')} /></Field>
        <button className="btn-primary">Schedule</button>
      </form>
    </Modal>
  )
}

const NEXT = {
  applied: [['shortlisted', 'Shortlist', 'btn-primary'], ['rejected', 'Reject', 'btn-danger']],
  shortlisted: [['schedule', 'Schedule interview', 'btn-primary'], ['rejected', 'Reject', 'btn-danger']],
  interview: [['selected', 'Select candidate', 'btn-primary'], ['rejected', 'Reject', 'btn-danger']],
}

function Pipeline({ jobId }) {
  const toast = useToast()
  const { data, loading, error, reload } = useAsync(() => api(`/api/jobs/${jobId}/applications`), [jobId])
  const [stage, setStage] = useState('all')
  const [openId, setOpenId] = useState(null)
  const [scheduling, setScheduling] = useState(null)
  const [viewing, setViewing] = useState(null)
  const move = async (a, to) => {
    if (to === 'schedule') return setScheduling(a)
    try { await api(`/api/applications/${a.application_id}/status`, { method: 'PATCH', body: { status: to } }); toast(`Moved to ${to}`); reload() }
    catch (e) { toast(e.message, 'err') }
  }
  if (loading) return <Loading />
  if (error) return <ErrorNote message={error} />
  const counts = Object.fromEntries(STAGES.map((s) => [s, data.filter((a) => a.status === s).length]))
  const rows = stage === 'all' ? data : data.filter((a) => a.status === stage)
  return (
    <>
      <div className="mb-5 flex flex-wrap gap-2">
        {[['all', 'All', data.length], ...STAGES.map((s) => [s, titleCase(s), counts[s]])].map(([k, label, n]) => (
          <button key={k} onClick={() => setStage(k)} aria-pressed={stage === k}
            className={`rounded-full px-4 py-1.5 text-sm font-semibold ${stage === k ? 'bg-ink text-white' : 'bg-white text-ink-soft hover:bg-mist-deep'}`}>{label} <span className="opacity-60">{n}</span></button>
        ))}
      </div>
      {rows.length === 0 && <Empty title="No applicants in this stage" hint="Applicants are ranked by match score as they arrive." />}
      <div className="space-y-3">
        {rows.map((a, idx) => {
          const open = openId === a.application_id
          return (
            <div key={a.application_id} className="card p-5">
              <div className="flex flex-wrap items-center gap-4">
                <span className="w-6 text-center font-display text-xl font-bold text-ink-mute">{idx + 1}</span>
                <div className="min-w-0 flex-1">
                  <button className="text-left text-lg font-bold hover:text-pine hover:underline" onClick={() => setViewing(a.candidate_id)}>{a.candidate_name}</button>
                  <p className="text-sm text-ink-soft">{a.candidate_email}</p>
                </div>
                <div className="w-48 max-sm:w-full"><MatchBar breakdown={a.score_breakdown} /></div>
                {a.match_score != null && <ScoreBadge score={a.match_score} size="lg" />}
                <StageBadge status={a.status} />
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-2">
                {(NEXT[a.status] || []).map(([to, label, cls]) => <button key={to} className={cls} onClick={() => move(a, to)}>{label}</button>)}
                <button className="btn-ghost ml-auto" onClick={() => setOpenId(open ? null : a.application_id)}>{open ? 'Hide' : 'Why this score?'}</button>
              </div>
              {open && (
                <div className="mt-4 grid gap-6 border-t border-mist-deep pt-4 md:grid-cols-2">
                  <div><p className="mb-3 text-sm font-semibold">{a.score_breakdown?._summary}</p><MatchDetail breakdown={a.score_breakdown} /></div>
                  <div className="space-y-4 text-sm">
                    {a.cover_letter && <div><p className="label">Cover letter</p><p className="whitespace-pre-line text-ink-soft">{a.cover_letter}</p></div>}
                    {a.interviews.length > 0 && <div><p className="label">Interviews</p>{a.interviews.map((i) => (
                      <p key={i.interview_id}>{fmtDateTime(i.scheduled_at)} · {titleCase(i.mode)} · <span className="font-semibold">{titleCase(i.status)}</span>
                        {i.feedback && <> · rated {i.feedback.rating}/5 ({titleCase(i.feedback.recommendation)})</>}</p>))}</div>}
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>
      {scheduling && <ScheduleModal app={scheduling} onClose={() => setScheduling(null)} onDone={() => { setScheduling(null); reload() }} />}
      {viewing && <CandidateModal id={viewing} onClose={() => setViewing(null)} />}
    </>
  )
}

function TalentPool({ jobId }) {
  const [min, setMin] = useState(30)
  const { data, loading, error } = useAsync(() => api(`/api/jobs/${jobId}/ranked-candidates`, { params: { scope: 'all', min_score: min, limit: 30 } }), [jobId, min])
  const [viewing, setViewing] = useState(null)
  const [open, setOpen] = useState(null)
  return (
    <>
      <div className="card mb-5 flex flex-wrap items-center gap-4 p-4">
        <p className="text-sm text-ink-soft">Everyone in the talent pool, ranked against this job, including people who haven't applied.</p>
        <label className="ml-auto flex items-center gap-3 text-sm font-semibold">Min score {min}%
          <input type="range" min="0" max="90" step="5" value={min} onChange={(e) => setMin(Number(e.target.value))} aria-label="Minimum score" /></label>
      </div>
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data?.length === 0 && <Empty title="No candidates above that score" hint="Lower the minimum score to see more of the pool." />}
      <div className="space-y-3">
        {data?.map((c) => (
          <div key={c.candidate_id} className="card p-5">
            <div className="flex flex-wrap items-center gap-4">
              <div className="min-w-0 flex-1">
                <button className="text-left text-lg font-bold hover:text-pine hover:underline" onClick={() => setViewing(c.candidate_id)}>{c.full_name}</button>
                <p className="text-sm text-ink-soft">{[c.headline, c.location, `${c.total_experience_years} yrs`].filter(Boolean).join(' · ')}</p>
              </div>
              <div className="w-48 max-sm:w-full"><MatchBar breakdown={c.breakdown} /></div>
              <ScoreBadge score={c.score} size="lg" />
              {c.application_status ? <StageBadge status={c.application_status} /> : <span className="rounded-full bg-amber-light px-2.5 py-1 text-xs font-semibold text-[#8A5A00]">Not applied</span>}
            </div>
            <button className="btn-ghost mt-2 px-0" onClick={() => setOpen(open === c.candidate_id ? null : c.candidate_id)}>{open === c.candidate_id ? 'Hide breakdown' : 'Why this score?'}</button>
            {open === c.candidate_id && <div className="mt-2 border-t border-mist-deep pt-3"><MatchDetail breakdown={c.breakdown} /></div>}
          </div>
        ))}
      </div>
      {viewing && <CandidateModal id={viewing} onClose={() => setViewing(null)} />}
    </>
  )
}

export default function JobApplicants() {
  const { id } = useParams()
  const [tab, setTab] = useState('pipeline')
  const { data: job, error } = useAsync(() => api(`/api/jobs/${id}`), [id])
  if (error) return <ErrorNote message={error} />
  return (
    <>
      <Link to="/recruiter/jobs" className="mb-3 inline-block text-sm font-semibold text-pine hover:underline">← All jobs</Link>
      <PageHeader title={job?.title || 'Loading…'} subtitle={job && `${job.is_remote ? 'Remote' : job.location} · ${job.applicant_count} applicant${job.applicant_count === 1 ? '' : 's'} · ${job.skills.filter((s) => s.importance === 'required').map((s) => s.name).join(', ')}`} />
      <Tabs value={tab} onChange={setTab} tabs={[{ id: 'pipeline', label: 'Applicant pipeline' }, { id: 'pool', label: 'Talent pool search' }]} />
      {tab === 'pipeline' ? <Pipeline jobId={id} /> : <TalentPool jobId={id} />}
    </>
  )
}
