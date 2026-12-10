import { useState } from 'react'
import { api } from '../lib/api.js'
import { Empty, ErrorNote, Loading, MatchBar, MatchDetail, Modal, PageHeader, ScoreBadge, StageBadge, StageTrack, fmtDate, fmtDateTime, titleCase, useAsync, useToast } from '../components/ui.jsx'

function History({ app, onClose }) {
  const { data, loading } = useAsync(() => api(`/api/applications/${app.application_id}/history`), [app.application_id])
  return (
    <Modal title={app.job_title} onClose={onClose} wide>
      <div className="grid gap-6 md:grid-cols-2">
        <div>
          <p className="label">Timeline</p>
          {loading && <Loading />}
          <ol className="relative ml-2 space-y-4 border-l-2 border-mist-deep pl-5">
            {data?.map((h) => (
              <li key={h.history_id} className="relative">
                <span className="absolute -left-[27px] top-1 h-3 w-3 rounded-full border-2 border-white bg-pine" />
                <StageBadge status={h.new_status} />
                <p className="mt-1 text-xs text-ink-mute">{fmtDateTime(h.changed_at)}</p>
              </li>
            ))}
          </ol>
        </div>
        <div className="rounded-xl bg-mist p-4">
          <div className="mb-3 flex items-center justify-between"><p className="label !mb-0">How you matched</p>{app.match_score != null && <ScoreBadge score={app.match_score} />}</div>
          <MatchDetail breakdown={app.score_breakdown} />
        </div>
      </div>
    </Modal>
  )
}

export default function CandidateApplications() {
  const toast = useToast()
  const { data, loading, error, reload } = useAsync(() => api('/api/applications/mine'))
  const [open, setOpen] = useState(null)
  const withdraw = async (a) => {
    if (!window.confirm(`Withdraw your application for ${a.job_title}?`)) return
    try { await api(`/api/applications/${a.application_id}`, { method: 'DELETE' }); toast('Application withdrawn'); reload() }
    catch (e) { toast(e.message, 'err') }
  }
  return (
    <>
      <PageHeader title="My applications" subtitle="Track every application from first submission to final decision." />
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data?.length === 0 && <Empty title="You haven't applied anywhere yet" hint="Browse open roles and apply with one click. Your match score is calculated automatically." />}
      <div className="space-y-4">
        {data?.map((a) => (
          <div key={a.application_id} className="card p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="text-lg font-bold">{a.job_title}</h3>
                <p className="text-sm text-ink-soft">{a.company} · applied {fmtDate(a.applied_at)}</p>
              </div>
              <div className="flex items-center gap-3">{a.match_score != null && <ScoreBadge score={a.match_score} />}<StageBadge status={a.status} /></div>
            </div>
            <div className="mt-4"><StageTrack status={a.status} /></div>
            {a.interviews.filter((i) => i.status === 'scheduled').map((i) => (
              <div key={i.interview_id} className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 rounded-xl bg-stage-interview/8 px-4 py-3 text-sm">
                <span className="font-semibold text-stage-interview">Interview · {fmtDateTime(i.scheduled_at)}</span>
                <span className="text-ink-soft">{i.duration_minutes} min · {titleCase(i.mode)}</span>
                {i.location_or_link && <span className="truncate text-ink-soft">{i.location_or_link}</span>}
              </div>
            ))}
            <div className="mt-4 flex gap-2">
              <button className="btn-outline" onClick={() => setOpen(a)}>View timeline & match</button>
              {a.status === 'applied' && <button className="btn-danger" onClick={() => withdraw(a)}>Withdraw</button>}
            </div>
          </div>
        ))}
      </div>
      {open && <History app={open} onClose={() => setOpen(null)} />}
    </>
  )
}
