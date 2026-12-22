import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent } from 'react'
import { api } from '../services/api'

const fieldClass =
  'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-950'
const buttonClass =
  'rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-60'
const panelClass =
  'rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900'
const taskStatuses = ['todo', 'in_progress', 'blocked', 'in_review', 'done', 'cancelled']

function ErrorMessage({ error }: { error: Error | null | undefined }) {
  if (!error) return null
  return (
    <p role="alert" className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-300">
      {error.message}
    </p>
  )
}

function localDateValue() {
  const date = new Date()
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset())
  return date.toISOString().slice(0, 10)
}

export function EmployeeDashboard() {
  const queryClient = useQueryClient()
  const profile = useQuery({ queryKey: ['my-employee-profile'], queryFn: api.myEmployeeProfile })
  const tasks = useQuery({
    queryKey: ['my-tasks'],
    queryFn: api.listMyTasks,
    enabled: Boolean(profile.data),
  })
  const workLogs = useQuery({
    queryKey: ['my-worklogs'],
    queryFn: api.listMyWorkLogs,
    enabled: Boolean(profile.data),
  })
  const statusMutation = useMutation({
    mutationFn: ({ taskId, status }: { taskId: string; status: string }) =>
      api.updateMyTaskStatus(taskId, status),
    onSuccess: async () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['my-tasks'] }),
      queryClient.invalidateQueries({ queryKey: ['projects'] }),
    ]),
  })
  const workLogMutation = useMutation({
    mutationFn: ({ taskId, workDate, hours, summary, blocker }: {
      taskId: string
      workDate: string
      hours: number
      summary: string
      blocker?: string
    }) => api.createMyWorkLog(taskId, {
      work_date: workDate,
      hours,
      summary,
      blocker,
    }),
    onSuccess: async () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['my-worklogs'] }),
      queryClient.invalidateQueries({ queryKey: ['projects'] }),
    ]),
  })

  const submitWorkLog = (event: FormEvent<HTMLFormElement>, taskId: string) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    workLogMutation.mutate(
      {
        taskId,
        workDate: String(values.get('work_date')),
        hours: Number(values.get('hours')),
        summary: String(values.get('summary')).trim(),
        blocker: String(values.get('blocker')).trim() || undefined,
      },
      { onSuccess: () => form.reset() },
    )
  }

  const taskNames = new Map(tasks.data?.map((task) => [task.id, task.title]))
  const loggedHours = workLogs.data?.reduce((total, log) => total + log.hours, 0) ?? 0

  return (
    <section className="space-y-6">
      <header>
        <p className="text-sm text-cyan-700 dark:text-cyan-300">Employee workspace</p>
        <h1 className="mt-1 text-2xl font-semibold">My work</h1>
        {profile.data && (
          <p className="mt-1 text-sm text-slate-500">
            {profile.data.full_name} · {profile.data.employee_code} · {profile.data.weekly_capacity_hours} h/week
          </p>
        )}
      </header>

      {profile.isLoading && <p className="text-sm text-slate-500">Loading your employee profile…</p>}
      <ErrorMessage error={profile.error} />

      {profile.data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <article className={panelClass}>
              <p className="text-sm text-slate-500">Assigned tasks</p>
              <p className="mt-3 text-2xl font-semibold">{tasks.data?.length ?? '—'}</p>
            </article>
            <article className={panelClass}>
              <p className="text-sm text-slate-500">Hours logged</p>
              <p className="mt-3 text-2xl font-semibold">{loggedHours}</p>
            </article>
          </div>

          <article className={panelClass}>
            <h2 className="font-semibold">Assigned work</h2>
            {tasks.isLoading && <p className="mt-3 text-sm text-slate-500">Loading assigned tasks…</p>}
            <ErrorMessage error={tasks.error} />
            <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
              {tasks.data?.map((task) => (
                <li key={task.id} className="py-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <p className="font-medium">{task.title}</p>
                      <p className="mt-1 text-xs text-slate-500">
                        {task.priority} priority · {task.estimated_hours} estimated hours
                        {task.due_date ? ` · Due ${task.due_date}` : ''}
                      </p>
                      {task.description && <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{task.description}</p>}
                    </div>
                    <label className="text-xs text-slate-500">Status
                      <select
                        aria-label={`Status for ${task.title}`}
                        value={task.status}
                        onChange={(event) => statusMutation.mutate({ taskId: task.id, status: event.target.value })}
                        disabled={statusMutation.isPending}
                        className={`${fieldClass} mt-1 min-w-36`}
                      >
                        {taskStatuses.map((status) => (
                          <option key={status} value={status}>{status.replaceAll('_', ' ')}</option>
                        ))}
                      </select>
                    </label>
                  </div>
                  <form onSubmit={(event) => submitWorkLog(event, task.id)} className="mt-4 grid gap-3 rounded-lg bg-slate-50 p-3 sm:grid-cols-2 dark:bg-slate-800">
                    <label className="text-xs">Work date
                      <input name="work_date" type="date" required defaultValue={localDateValue()} className={fieldClass} />
                    </label>
                    <label className="text-xs">Hours worked
                      <input name="hours" type="number" min="0.1" max="24" step="0.1" required className={fieldClass} />
                    </label>
                    <label className="text-xs sm:col-span-2">Summary
                      <textarea name="summary" required minLength={2} rows={2} className={fieldClass} />
                    </label>
                    <label className="text-xs sm:col-span-2">Blocker (optional)
                      <input name="blocker" className={fieldClass} />
                    </label>
                    <div className="sm:col-span-2">
                      <button className={buttonClass} disabled={workLogMutation.isPending}>
                        {workLogMutation.isPending ? 'Saving…' : 'Log work'}
                      </button>
                    </div>
                  </form>
                </li>
              ))}
              {tasks.data?.length === 0 && <li className="py-3 text-sm text-slate-500">No tasks are assigned to you yet.</li>}
            </ul>
            <ErrorMessage error={statusMutation.error} />
            <ErrorMessage error={workLogMutation.error} />
          </article>

          <article className={panelClass}>
            <h2 className="font-semibold">My work log</h2>
            {workLogs.isLoading && <p className="mt-3 text-sm text-slate-500">Loading work logs…</p>}
            <ErrorMessage error={workLogs.error} />
            <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
              {workLogs.data?.map((log) => (
                <li key={log.id} className="py-3">
                  <div className="flex flex-wrap justify-between gap-2">
                    <p className="font-medium">{taskNames.get(log.task_id) || 'Assigned task'} · {log.hours} hours</p>
                    <p className="text-xs text-slate-500">{log.work_date}</p>
                  </div>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{log.summary}</p>
                  {log.blocker && <p className="mt-1 text-sm text-amber-700 dark:text-amber-300">Blocker: {log.blocker}</p>}
                </li>
              ))}
              {workLogs.data?.length === 0 && <li className="py-3 text-sm text-slate-500">You have not logged any work yet.</li>}
            </ul>
          </article>
        </>
      )}
    </section>
  )
}
