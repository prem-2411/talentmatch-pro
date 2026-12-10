import { Link } from 'react-router-dom'
import { api } from '../lib/api.js'
import Chart from '../components/Chart.jsx'
import { ErrorNote, Loading, PageHeader, Stat, fmtDateTime, useAsync } from '../components/ui.jsx'
import { useAuth } from '../lib/auth.jsx'
import { Kpis } from './Analytics.jsx'

export function RecruiterHome() {
  const { user } = useAuth()
  const ov = useAsync(() => api('/api/analytics/overview'))
  const ch = useAsync(() => api('/api/analytics/charts'))
  const iv = useAsync(() => api('/api/interviews', { params: { status: 'scheduled' } }))
  return (
    <>
      <PageHeader title={`Hello, ${user.full_name.split(' ')[0]}`} subtitle="Here's where your hiring stands today." actions={<Link className="btn-primary" to="/recruiter/jobs">Manage jobs</Link>} />
      {ov.loading && <Loading />}
      {ov.error && <ErrorNote message={ov.error} />}
      {ov.data && <Kpis kpis={ov.data.kpis} />}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card p-5 lg:col-span-2"><h3 className="font-bold">Hiring funnel</h3>{ch.data ? <Chart figure={ch.data.funnel} height={260} /> : <Loading />}</div>
        <div className="card p-5">
          <h3 className="mb-3 font-bold">Next interviews</h3>
          {iv.data?.length === 0 && <p className="text-sm text-ink-mute">No interviews scheduled.</p>}
          <ul className="space-y-3">
            {iv.data?.sort((a, b) => new Date(a.scheduled_at) - new Date(b.scheduled_at)).slice(0, 5).map((i) => (
              <li key={i.interview_id} className="text-sm"><p className="font-semibold">{i.candidate_name}</p><p className="text-ink-soft">{i.job_title} · {fmtDateTime(i.scheduled_at)}</p></li>
            ))}
          </ul>
          <Link to="/recruiter/interviews" className="mt-4 inline-block text-sm font-semibold text-pine hover:underline">All interviews →</Link>
        </div>
      </div>
    </>
  )
}

export function AdminHome() {
  const st = useAsync(() => api('/api/admin/stats'))
  const ov = useAsync(() => api('/api/analytics/overview'))
  return (
    <>
      <PageHeader title="Platform overview" subtitle="System-wide activity across all recruiters and candidates." />
      {st.loading && <Loading />}
      {st.error && <ErrorNote message={st.error} />}
      {st.data && (
        <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Stat label="Candidates" value={st.data.users.candidate ?? 0} />
          <Stat label="Recruiters" value={st.data.users.recruiter ?? 0} />
          <Stat label="Open jobs" value={st.data.open_jobs} sub={`${st.data.jobs} total`} />
          <Stat label="Applications" value={st.data.applications} sub={`${st.data.interviews} interviews`} />
        </div>
      )}
      {ov.data && <Kpis kpis={ov.data.kpis} />}
    </>
  )
}
