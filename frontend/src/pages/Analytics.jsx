import { api } from '../lib/api.js'
import Chart from '../components/Chart.jsx'
import { ErrorNote, Loading, PageHeader, Stat, useAsync } from '../components/ui.jsx'

export function Kpis({ kpis }) {
  return (
    <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-5">
      <Stat label="Open jobs" value={kpis.open_jobs} sub={`${kpis.total_jobs} total`} />
      <Stat label="Applications" value={kpis.applications} />
      <Stat label="Upcoming interviews" value={kpis.upcoming_interviews} />
      <Stat label="Hires" value={kpis.hires} />
      <Stat label="Avg match score" value={kpis.avg_match_score != null ? `${kpis.avg_match_score}%` : '—'} />
    </div>
  )
}

const ChartCard = ({ title, sub, children }) => (
  <div className="card p-5"><h3 className="text-base font-bold">{title}</h3>{sub && <p className="mb-2 text-xs text-ink-mute">{sub}</p>}{children}</div>
)

export function AnalyticsBody() {
  const ov = useAsync(() => api('/api/analytics/overview'))
  const ch = useAsync(() => api('/api/analytics/charts'))
  if (ov.loading || ch.loading) return <Loading label="Crunching numbers…" />
  if (ov.error || ch.error) return <ErrorNote message={ov.error || ch.error} />
  const { kpis, conversion, by_job } = ov.data
  return (
    <>
      <Kpis kpis={kpis} />
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[['Applied → shortlisted', conversion.application_to_shortlist], ['Shortlisted → interview', conversion.shortlist_to_interview],
          ['Interview → selected', conversion.interview_to_selected], ['Overall selection rate', conversion.overall_selection_rate]].map(([l, v]) => (
          <div key={l} className="card p-4">
            <p className="label !mb-2">{l}</p>
            <div className="flex items-end gap-3"><span className="font-display text-3xl font-bold">{v}%</span></div>
            <div className="mt-2 h-1.5 rounded-full bg-mist-deep"><div className="h-full rounded-full bg-pine" style={{ width: `${Math.min(v, 100)}%` }} /></div>
          </div>
        ))}
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Hiring funnel" sub="How many applications reached each stage"><Chart figure={ch.data.funnel} /></ChartCard>
        <ChartCard title="Applications over time" sub="Monthly applications and hires"><Chart figure={ch.data.trends} /></ChartCard>
        <ChartCard title="Most in-demand skills" sub="Skills across open jobs"><Chart figure={ch.data.skills} /></ChartCard>
        <ChartCard title="Selection rate by job" sub="Share of applicants selected"><Chart figure={ch.data.conversion} /></ChartCard>
      </div>
      {by_job.length > 0 && (
        <div className="card mt-6 overflow-x-auto p-5">
          <h3 className="mb-3 text-base font-bold">Job performance</h3>
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-ink-mute"><tr><th className="pb-2">Job</th><th>Applicants</th><th>Selected</th><th>Conversion</th><th>Avg match</th></tr></thead>
            <tbody className="divide-y divide-mist-deep">
              {by_job.map((j) => (
                <tr key={j.job_id}><td className="py-2.5 font-semibold">{j.job_title}</td><td>{j.applicants}</td><td>{j.selected}</td><td>{j.conversion_pct}%</td><td>{j.avg_match_score ?? '—'}%</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}

export default function Analytics() {
  return (<><PageHeader title="Recruitment analytics" subtitle="Funnel, trends and skill demand across your hiring." /><AnalyticsBody /></>)
}
