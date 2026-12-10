import { useState } from 'react'
import { api } from '../lib/api.js'
import { Empty, ErrorNote, Field, Loading, Modal, PageHeader, fmtDate, titleCase, useAsync, useToast } from '../components/ui.jsx'
import { useAuth } from '../lib/auth.jsx'

export function Users() {
  const { user: me } = useAuth()
  const toast = useToast()
  const [role, setRole] = useState('')
  const [q, setQ] = useState('')
  const { data, loading, error, reload } = useAsync(() => api('/api/admin/users', { params: { role, q } }), [role, q])
  const [creating, setCreating] = useState(false)
  const [f, setF] = useState({ full_name: '', email: '', password: '', role: 'recruiter', company_name: '' })
  const toggle = async (u) => {
    try { await api(`/api/admin/users/${u.user_id}`, { method: 'PATCH', body: { is_active: !u.is_active } }); toast(u.is_active ? 'User deactivated' : 'User reactivated'); reload() }
    catch (e) { toast(e.message, 'err') }
  }
  const create = async (e) => {
    e.preventDefault()
    try { await api('/api/admin/users', { method: 'POST', body: { ...f, company_name: f.role === 'recruiter' ? f.company_name : null } }); toast('User created'); setCreating(false); reload() }
    catch (err) { toast(err.message, 'err') }
  }
  return (
    <>
      <PageHeader title="Users" subtitle="Create accounts and control access." actions={<button className="btn-primary" onClick={() => setCreating(true)}>+ New user</button>} />
      <div className="card mb-4 flex flex-wrap gap-3 p-4">
        <input className="input max-w-xs" placeholder="Search name or email" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search users" />
        <select className="input w-44" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Role"><option value="">All roles</option><option value="admin">Admin</option><option value="recruiter">Recruiter</option><option value="candidate">Candidate</option></select>
      </div>
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data?.length === 0 && <Empty title="No users match" />}
      {data?.length > 0 && (
        <div className="card overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-mist text-xs uppercase tracking-wide text-ink-mute"><tr><th className="p-3">Name</th><th>Email</th><th>Role</th><th>Joined</th><th>Status</th><th /></tr></thead>
            <tbody className="divide-y divide-mist-deep">
              {data.map((u) => (
                <tr key={u.user_id}>
                  <td className="p-3 font-semibold">{u.full_name}</td><td>{u.email}</td><td className="capitalize">{u.role_name}</td><td>{fmtDate(u.created_at)}</td>
                  <td><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${u.is_active ? 'bg-stage-selected/10 text-stage-selected' : 'bg-stage-rejected/10 text-stage-rejected'}`}>{u.is_active ? 'Active' : 'Deactivated'}</span></td>
                  <td className="pr-3 text-right">{u.user_id !== me.user_id && <button className="btn-ghost px-2 py-1 text-xs" onClick={() => toggle(u)}>{u.is_active ? 'Deactivate' : 'Reactivate'}</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {creating && (
        <Modal title="New user" onClose={() => setCreating(false)}>
          <form onSubmit={create} className="space-y-4">
            <Field label="Full name"><input className="input" required value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} /></Field>
            <Field label="Email"><input className="input" type="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></Field>
            <Field label="Temporary password" hint="At least 8 characters"><input className="input" type="password" required minLength={8} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>
            <Field label="Role"><select className="input" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}><option value="recruiter">Recruiter</option><option value="admin">Admin</option><option value="candidate">Candidate</option></select></Field>
            {f.role === 'recruiter' && <Field label="Company"><input className="input" required value={f.company_name} onChange={(e) => setF({ ...f, company_name: e.target.value })} /></Field>}
            <button className="btn-primary">Create user</button>
          </form>
        </Modal>
      )}
    </>
  )
}

export function AuditLog() {
  const [table, setTable] = useState('')
  const [action, setAction] = useState('')
  const { data, loading, error } = useAsync(() => api('/api/admin/audit-log', { params: { table, action, limit: 150 } }), [table, action])
  const summarize = (v) => (v ? Object.entries(v).map(([k, x]) => `${k}: ${x}`).join(' · ') : '')
  const tone = { INSERT: 'bg-stage-selected/10 text-stage-selected', UPDATE: 'bg-stage-shortlisted/10 text-stage-shortlisted', DELETE: 'bg-stage-rejected/10 text-stage-rejected' }
  return (
    <>
      <PageHeader title="Audit log" subtitle="Every change to users, jobs, applications and interviews is recorded by database triggers." />
      <div className="card mb-4 flex flex-wrap gap-3 p-4">
        <select className="input w-52" value={table} onChange={(e) => setTable(e.target.value)} aria-label="Table"><option value="">All tables</option>
          {['users', 'jobs', 'applications', 'interviews', 'interview_feedback'].map((t) => <option key={t} value={t}>{t}</option>)}</select>
        <select className="input w-40" value={action} onChange={(e) => setAction(e.target.value)} aria-label="Action"><option value="">All actions</option><option>INSERT</option><option>UPDATE</option><option>DELETE</option></select>
      </div>
      {loading && <Loading />}
      {error && <ErrorNote message={error} />}
      {data?.length === 0 && <Empty title="No audit entries" />}
      {data?.length > 0 && (
        <div className="card overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-mist text-xs uppercase tracking-wide text-ink-mute"><tr><th className="p-3">When</th><th>Table</th><th>Record</th><th>Action</th><th>Change</th><th>By</th></tr></thead>
            <tbody className="divide-y divide-mist-deep">
              {data.map((r) => (
                <tr key={r.audit_id} className="align-top">
                  <td className="whitespace-nowrap p-3 text-ink-soft">{r.changed_at ? new Date(r.changed_at).toLocaleString() : ''}</td>
                  <td className="font-semibold">{r.table_name}</td><td>#{r.record_id}</td>
                  <td><span className={`rounded px-2 py-0.5 text-xs font-bold ${tone[r.action]}`}>{r.action}</span></td>
                  <td className="max-w-md text-xs text-ink-soft">{r.old_values && <span className="line-through opacity-60">{summarize(r.old_values)} </span>}{summarize(r.new_values)}</td>
                  <td>{r.changed_by_name || (r.changed_by ? `#${r.changed_by}` : <span className="text-ink-mute">system</span>)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
