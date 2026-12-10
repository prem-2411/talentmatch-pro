import { useState } from 'react'
import { api } from '../lib/api.js'
import { JobCard, JobModal } from '../components/JobCard.jsx'
import { Empty, ErrorNote, Loading, PageHeader, useAsync } from '../components/ui.jsx'

export function Recommended() {
  const { data, loading, error, reload } = useAsync(() => api('/api/candidates/me/recommendations', { params: { limit: 12 } }))
  const [open, setOpen] = useState(null)
  return (
    <>
      <PageHeader title="Recommended for you" subtitle="Open roles ranked by how well your profile matches. Complete your profile to sharpen the scores." />
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data && data.length === 0 && <Empty title="No open roles to recommend" hint="You may have applied to everything available. Check back soon." />}
      <div className="grid gap-4 lg:grid-cols-2">{data?.map((j) => <JobCard key={j.job_id} job={j} onOpen={setOpen} />)}</div>
      {open && <JobModal job={open} onClose={() => setOpen(null)} onApplied={reload} />}
    </>
  )
}

export function BrowseJobs() {
  const [f, setF] = useState({ q: '', location: '', skill: '', employment_type: '', remote: '' })
  const [page, setPage] = useState(1)
  const [open, setOpen] = useState(null)
  const params = { ...f, remote: f.remote === '' ? undefined : f.remote, page, page_size: 8 }
  const { data, loading, error, reload } = useAsync(() => api('/api/jobs', { params }), [JSON.stringify(params)])
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setPage(1) }
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  return (
    <>
      <PageHeader title="Browse jobs" subtitle={data ? `${data.total} open role${data.total === 1 ? '' : 's'}` : ' '} />
      <div className="card mb-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
        <input className="input" placeholder="Search title or keyword" value={f.q} onChange={set('q')} aria-label="Search" />
        <input className="input" placeholder="Location" value={f.location} onChange={set('location')} aria-label="Location" />
        <input className="input" placeholder="Skill (e.g. Python)" value={f.skill} onChange={set('skill')} aria-label="Skill" />
        <select className="input" value={f.employment_type} onChange={set('employment_type')} aria-label="Employment type">
          <option value="">Any type</option><option value="full_time">Full time</option><option value="part_time">Part time</option>
          <option value="contract">Contract</option><option value="internship">Internship</option>
        </select>
        <select className="input" value={f.remote} onChange={set('remote')} aria-label="Work mode">
          <option value="">Remote or onsite</option><option value="true">Remote only</option><option value="false">Onsite only</option>
        </select>
      </div>
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data?.items.length === 0 && <Empty title="No jobs match those filters" hint="Try removing a filter or searching a broader keyword." />}
      <div className="grid gap-4 lg:grid-cols-2">{data?.items.map((j) => <JobCard key={j.job_id} job={j} onOpen={setOpen} />)}</div>
      {data && pages > 1 && (
        <div className="mt-6 flex items-center justify-center gap-3">
          <button className="btn-outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span className="text-sm text-ink-soft">Page {page} of {pages}</span>
          <button className="btn-outline" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
      {open && <JobModal job={open} onClose={() => setOpen(null)} onApplied={reload} />}
    </>
  )
}
