import { Activity, Database, ShieldCheck } from 'lucide-react'

function App() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-6xl items-center px-6 py-16">
        <section className="w-full">
          <div className="mb-8 flex items-center gap-3">
            <div className="grid h-11 w-11 place-items-center rounded-xl bg-cyan-500 text-slate-950">
              <Activity size={24} />
            </div>
            <div>
              <p className="text-sm font-medium uppercase tracking-[0.24em] text-cyan-400">TaskPilot AI</p>
              <p className="text-sm text-slate-400">Enterprise platform foundation</p>
            </div>
          </div>
          <h1 className="max-w-3xl text-5xl font-semibold leading-tight">
            Project management with <span className="text-cyan-400">workforce intelligence</span>.
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
            Phase 1 foundation is running independently with a versioned API and tenant-ready architecture.
          </p>
          <div className="mt-10 grid gap-4 md:grid-cols-2">
            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <Database className="text-cyan-400" />
              <h2 className="mt-4 font-semibold">PostgreSQL foundation</h2>
              <p className="mt-2 text-sm leading-6 text-slate-400">SQLAlchemy, async sessions, and Alembic migrations.</p>
            </article>
            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <ShieldCheck className="text-cyan-400" />
              <h2 className="mt-4 font-semibold">Security-first design</h2>
              <p className="mt-2 text-sm leading-6 text-slate-400">Tenant isolation, RBAC, and authenticated API boundaries.</p>
            </article>
          </div>
        </section>
      </div>
    </main>
  )
}

export default App
