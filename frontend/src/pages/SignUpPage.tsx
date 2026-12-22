import { useState, type FormEvent } from 'react'
import { Activity } from 'lucide-react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { api } from '../services/api'

export function SignUpPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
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
      await api.register({
        organization_name: String(form.get('organization_name')).trim(),
        organization_slug: String(form.get('organization_slug')).trim(),
        billing_email: String(form.get('billing_email')).trim() || undefined,
        admin_full_name: String(form.get('admin_full_name')).trim(),
        admin_email: String(form.get('admin_email')).trim(),
        password: String(form.get('password')),
      })
      navigate('/login', {
        replace: true,
        state: {
          organizationSlug: String(form.get('organization_slug')).trim(),
          email: String(form.get('admin_email')).trim(),
          registered: true,
        },
      })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Account creation failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-4 py-10 text-slate-100">
      <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-slate-900 p-7 shadow-2xl">
        <div className="mb-7 flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-cyan-500 text-slate-950">
            <Activity size={24} />
          </div>
          <div>
            <h1 className="text-lg font-semibold">Create your workspace</h1>
            <p className="text-sm text-slate-400">Start with your company and administrator account</p>
          </div>
        </div>
        <form onSubmit={submit} className="space-y-4">
          <label className="block text-sm">
            Company name
            <input name="organization_name" minLength={2} maxLength={255} required className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
          </label>
          <label className="block text-sm">
            Workspace slug
            <input name="organization_slug" pattern="[a-z0-9]+(?:-[a-z0-9]+)*" maxLength={255} required placeholder="your-company" className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
            <span className="mt-1 block text-xs text-slate-500">Lowercase letters, numbers, and hyphens only.</span>
          </label>
          <label className="block text-sm">
            Administrator name
            <input name="admin_full_name" minLength={2} maxLength={255} required autoComplete="name" className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
          </label>
          <label className="block text-sm">
            Administrator email
            <input name="admin_email" type="email" pattern="[^\s@]+@[^\s@]+\.[^\s@]+" title="Enter a complete email address, such as name@company.com." required autoComplete="email" className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
            <span className="mt-1 block text-xs text-slate-500">Enter a complete email address, such as name@company.com.</span>
          </label>
          <label className="block text-sm">
            Billing email <span className="text-slate-500">(optional)</span>
            <input name="billing_email" type="email" pattern="[^\s@]+@[^\s@]+\.[^\s@]+" title="Enter a complete email address, such as name@company.com." className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
          </label>
          <label className="block text-sm">
            Password
            <input name="password" type="password" minLength={12} maxLength={128} required autoComplete="new-password" className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 outline-none focus:border-cyan-400" />
            <span className="mt-1 block text-xs text-slate-500">Use at least 12 characters.</span>
          </label>
          {error && <p role="alert" className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button type="submit" disabled={submitting} className="w-full rounded-lg bg-cyan-500 px-4 py-2.5 font-semibold text-slate-950 disabled:opacity-60">
            {submitting ? 'Creating account...' : 'Create account'}
          </button>
        </form>
        <p className="mt-6 text-center text-sm text-slate-400">
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-cyan-400 hover:text-cyan-300">
            Sign in
          </Link>
        </p>
      </div>
    </main>
  )
}
