import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Activity } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'

export function EmployeeInviteAcceptancePage() {
  const { acceptEmployeeInvite } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const token = new URLSearchParams(location.search).get('token') ?? ''
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password'))
    if (password !== String(form.get('confirm_password'))) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      await acceptEmployeeInvite(token, password)
      navigate('/employee', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not set up your employee account.')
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
            <p className="text-sm text-slate-400">Employee account setup</p>
          </div>
        </div>
        <h2 className="text-xl font-semibold">Set your password</h2>
        <p className="mt-2 text-sm text-slate-400">
          Choose a password with at least 12 characters to open your employee workspace.
        </p>
        {!token && (
          <p role="alert" className="mt-5 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-300">
            This setup link is missing its invitation token. Ask your manager for a new link.
          </p>
        )}
        {token && (
          <form onSubmit={submit} className="mt-5 space-y-4">
            <label className="block text-sm">
              Password
              <input
                name="password"
                type="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={128}
                required
                className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400"
              />
            </label>
            <label className="block text-sm">
              Confirm password
              <input
                name="confirm_password"
                type="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={128}
                required
                className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400"
              />
            </label>
            {error && <p role="alert" className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-cyan-500 px-4 py-2.5 font-semibold text-slate-950 disabled:opacity-60"
            >
              {submitting ? 'Setting up account…' : 'Set password and continue'}
            </button>
          </form>
        )}
        {!token && (
          <p className="mt-5 text-center text-sm text-slate-400">
            <Link to="/login" className="font-medium text-cyan-400 hover:text-cyan-300">Return to sign in</Link>
          </p>
        )}
      </div>
    </main>
  )
}
