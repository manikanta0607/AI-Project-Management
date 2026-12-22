export function SuperAdminDashboard() {
  return (
    <section>
      <p className="text-sm text-cyan-700 dark:text-cyan-300">Platform administration</p>
      <h1 className="mt-1 text-2xl font-semibold">Super Admin overview</h1>
      <div className="mt-6 grid gap-4 md:grid-cols-3">
        {[
          ['Organizations', 'Loaded from platform data'],
          ['Subscriptions', 'Configured in later phase'],
          ['Audit events', 'No audit events recorded'],
        ].map(([label, value]) => (
          <article key={label} className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-sm text-slate-500">{label}</p>
            <p className="mt-3 font-semibold">{value}</p>
          </article>
        ))}
      </div>
    </section>
  )
}
