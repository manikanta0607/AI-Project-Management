import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export function ProtectedRoute() {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center bg-slate-950 text-slate-300">
        Loading workspace...
      </div>
    )
  }

  return user ? <Outlet /> : <Navigate to="/login" replace />
}
