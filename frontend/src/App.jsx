import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import { Loading } from './components/ui.jsx'
import { homeFor, useAuth } from './lib/auth.jsx'
import { Login, Register } from './pages/Auth.jsx'
import { BrowseJobs, Recommended } from './pages/CandidateJobs.jsx'
import CandidateApplications from './pages/CandidateApplications.jsx'
import CandidateProfile from './pages/CandidateProfile.jsx'
import RecruiterJobs from './pages/RecruiterJobs.jsx'
import JobApplicants from './pages/JobApplicants.jsx'
import Interviews from './pages/Interviews.jsx'
import Analytics from './pages/Analytics.jsx'
import { AdminHome, RecruiterHome } from './pages/Dashboards.jsx'
import { AuditLog, Users } from './pages/Admin.jsx'

function Protected({ role }) {
  const { user, loading } = useAuth()
  if (loading) return <Loading />
  if (!user) return <Navigate to="/login" replace />
  if (user.role_name !== role) return <Navigate to={homeFor(user.role_name)} replace />
  return <Layout />
}

export default function App() {
  const { user, loading } = useAuth()
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/candidate" element={<Protected role="candidate" />}>
        <Route index element={<Recommended />} />
        <Route path="jobs" element={<BrowseJobs />} />
        <Route path="applications" element={<><CandidateApplications /><div className="mt-10"><h2 className="mb-3 text-xl font-bold">Interviews</h2><Interviews /></div></>} />
        <Route path="profile" element={<CandidateProfile />} />
      </Route>
      <Route path="/recruiter" element={<Protected role="recruiter" />}>
        <Route index element={<RecruiterHome />} />
        <Route path="jobs" element={<RecruiterJobs />} />
        <Route path="jobs/:id" element={<JobApplicants />} />
        <Route path="interviews" element={<Interviews />} />
        <Route path="analytics" element={<Analytics />} />
      </Route>
      <Route path="/admin" element={<Protected role="admin" />}>
        <Route index element={<AdminHome />} />
        <Route path="users" element={<Users />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="audit" element={<AuditLog />} />
      </Route>
      <Route path="*" element={loading ? <Loading /> : <Navigate to={user ? homeFor(user.role_name) : '/login'} replace />} />
    </Routes>
  )
}
