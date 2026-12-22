import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { ProtectedRoute } from './components/ProtectedRoute'
import { EmployeeDashboard } from './pages/EmployeeDashboard'
import { LoginPage } from './pages/LoginPage'
import { SignUpPage } from './pages/SignUpPage'
import { ManagerDashboard } from './pages/ManagerDashboard'
import { ProjectsDashboard } from './pages/ProjectsDashboard'
import { TasksDashboard } from './pages/TasksDashboard'
import { AllocationsDashboard } from './pages/AllocationsDashboard'
import { SuperAdminDashboard } from './pages/SuperAdminDashboard'
import { EmployeeInviteAcceptancePage } from './pages/EmployeeInviteAcceptancePage'

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignUpPage />} />
      <Route path="/accept-invite" element={<EmployeeInviteAcceptancePage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route path="/" element={<Navigate to="/manager" replace />} />
          <Route path="/super-admin" element={<SuperAdminDashboard />} />
          <Route path="/manager" element={<ManagerDashboard />} />
          <Route path="/projects" element={<ProjectsDashboard />} />
          <Route path="/tasks" element={<TasksDashboard />} />
          <Route path="/allocations" element={<AllocationsDashboard />} />
          <Route path="/employee" element={<EmployeeDashboard />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
