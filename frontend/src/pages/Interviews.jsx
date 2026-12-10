import { useState } from 'react'
import { api } from '../lib/api.js'
import { Empty, ErrorNote, Field, Loading, Modal, PageHeader, StageBadge, Tabs, fmtDateTime, titleCase, useAsync, useToast } from '../components/ui.jsx'
import { useAuth } from '../lib/auth.jsx'

function FeedbackModal({ iv, onClose, onDone }) {
  const toast = useToast()
  const [f, setF] = useState({ rating: 4, recommendation: 'hire', comments: '' })
  const submit = async (e) => {
    e.preventDefault()
    try { await api(`/api/interviews/${iv.interview_id}/feedback`, { method: 'POST', body: { ...f, rating: Number(f.rating), comments: f.comments || null } }); toast('Feedback saved'); onDone() }
    catch (err) { toast(err.message, 'err') }
  }
  return (
    <Modal title={`Feedback · ${iv.candidate_name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Overall rating">
          <div className="flex gap-2" role="radiogroup">
            {[1, 2, 3, 4, 5].map((n) => (
              <button key={n} type="button" role="radio" aria-checked={Number(f.rating) === n} onClick={() => setF({ ...f, rating: n })}
                className={`h-11 w-11 rounded-lg border text-lg font-bold ${Number(f.rating) === n ? 'border-pine bg-pine text-white' : 'border-mist-line bg-white'}`}>{n}</button>
            ))}
          </div>
        </Field>
        <Field label="Recommendation"><select className="input" value={f.recommendation} onChange={(e) => setF({ ...f, recommendation: e.target.value })}>
          {['strong_hire', 'hire', 'no_hire', 'strong_no_hire'].map((r) => <option key={r} value={r}>{titleCase(r)}</option>)}</select></Field>
        <Field label="Comments"><textarea className="input min-h-24" value={f.comments} onChange={(e) => setF({ ...f, comments: e.target.value })} /></Field>
        <button className="btn-primary">Submit feedback</button>
      </form>
    </Modal>
  )
}

export default function Interviews() {
  const { user } = useAuth()
  const toast = useToast()
  const [tab, setTab] = useState('scheduled')
  const { data, loading, error, reload } = useAsync(() => api('/api/interviews'))
  const [fb, setFb] = useState(null)
  const isCandidate = user.role_name === 'candidate'
  const cancel = async (iv) => {
    if (!window.confirm('Cancel this interview?')) return
    try { await api(`/api/interviews/${iv.interview_id}`, { method: 'PATCH', body: { status: 'cancelled' } }); toast('Interview cancelled'); reload() } catch (e) { toast(e.message, 'err') }
  }
  const rows = (data || []).filter((i) => i.status === tab).sort((a, b) => (tab === 'scheduled' ? new Date(a.scheduled_at) - new Date(b.scheduled_at) : new Date(b.scheduled_at) - new Date(a.scheduled_at)))
  const count = (s) => (data || []).filter((i) => i.status === s).length
  return (
    <>
      <PageHeader title="Interviews" subtitle={isCandidate ? 'Your upcoming and past interviews.' : 'Schedule from a shortlisted applicant, then record feedback afterwards.'} />
      <Tabs value={tab} onChange={setTab} tabs={[{ id: 'scheduled', label: `Upcoming (${count('scheduled')})` }, { id: 'completed', label: `Completed (${count('completed')})` }, { id: 'cancelled', label: `Cancelled (${count('cancelled')})` }]} />
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data && rows.length === 0 && <Empty title="Nothing here" hint={tab === 'scheduled' ? 'Shortlist an applicant and schedule an interview from the job pipeline.' : undefined} />}
      <div className="space-y-3">
        {rows.map((iv) => (
          <div key={iv.interview_id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
            <div className="flex items-center gap-4">
              <div className="w-16 rounded-xl bg-stage-interview/10 py-2 text-center text-stage-interview">
                <p className="text-xs font-bold uppercase">{new Date(iv.scheduled_at).toLocaleDateString(undefined, { month: 'short' })}</p>
                <p className="font-display text-2xl font-bold leading-none">{new Date(iv.scheduled_at).getDate()}</p>
              </div>
              <div>
                <h3 className="text-lg font-bold">{isCandidate ? iv.job_title : iv.candidate_name}</h3>
                <p className="text-sm text-ink-soft">{isCandidate ? '' : `${iv.job_title} · `}{fmtDateTime(iv.scheduled_at)} · {iv.duration_minutes} min · {titleCase(iv.mode)}{!isCandidate && ` · with ${iv.interviewer_name}`}</p>
                {iv.location_or_link && <p className="text-sm text-pine">{iv.location_or_link}</p>}
                {iv.feedback && <p className="mt-1 text-sm">Rated <b>{iv.feedback.rating}/5</b> · {titleCase(iv.feedback.recommendation)}{iv.feedback.comments && ` · “${iv.feedback.comments}”`}</p>}
              </div>
            </div>
            {!isCandidate && iv.status === 'scheduled' && (
              <div className="flex gap-2"><button className="btn-primary" onClick={() => setFb(iv)}>Add feedback</button><button className="btn-ghost" onClick={() => cancel(iv)}>Cancel</button></div>
            )}
          </div>
        ))}
      </div>
      {fb && <FeedbackModal iv={fb} onClose={() => setFb(null)} onDone={() => { setFb(null); reload() }} />}
    </>
  )
}
