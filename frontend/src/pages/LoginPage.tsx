import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Activity } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const registration = location.state as
    | { organizationSlug?: string; email?: string; registered?: boolean }
    | null
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) {
    return <Navigate to="/manager" replace />
  }

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    const form = new FormData(event.currentTarget)
    try {
      await login({
        organization_slug: String(form.get('organization_slug')),
        email: String(form.get('email')),
        password: String(form.get('password')),
      })
      navigate('/manager')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Sign-in failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-4 text-slate-100">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-7 shadow-2xl">
        <div className="mb-8 flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-cyan-500 text-slate-950">
            <Activity size={24} />
          </div>
          <div>
            <h1 className="text-lg font-semibold">TaskPilot AI</h1>
            <p className="text-sm text-slate-400">Enterprise sign in</p>
          </div>
        </div>
        {registration?.registered && (
          <p role="status" className="mb-5 rounded-lg bg-emerald-500/10 px-3 py-2 text-sm text-emerald-300">
            Account created. Sign in to continue.
          </p>
        )}
        <form onSubmit={submit} className="space-y-4">
          <label className="block text-sm">
            Organization slug
            <input name="organization_slug" defaultValue={registration?.organizationSlug} required className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
          </label>
          <label className="block text-sm">
            Email
            <input name="email" type="email" defaultValue={registration?.email} required className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
          </label>
          <label className="block text-sm">
            Password
            <input name="password" type="password" required className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
          </label>
          {error && <p role="alert" className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button type="submit" disabled={submitting} className="w-full rounded-lg bg-cyan-500 px-4 py-2.5 font-semibold text-slate-950 disabled:opacity-60">
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
        <p className="mt-6 text-center text-sm text-slate-400">
          New to TaskPilot?{' '}
          <Link to="/signup" className="font-medium text-cyan-400 hover:text-cyan-300">
            Create an account
          </Link>
        </p>
      </div>
    </main>
  )
}
