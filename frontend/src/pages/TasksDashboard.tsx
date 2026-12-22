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
  const now = new Date()
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset())
  return now.toISOString().slice(0, 10)
}

export function TasksDashboard() {
  const queryClient = useQueryClient()
  const projects = useQuery({ queryKey: ['projects'], queryFn: api.listProjects })
  const employees = useQuery({ queryKey: ['employees'], queryFn: api.listEmployees })
  const tasks = useQuery({ queryKey: ['tasks'], queryFn: api.listTasks })
  const workLogs = useQuery({ queryKey: ['worklogs'], queryFn: api.listWorkLogs })

  const createTaskMutation = useMutation({
    mutationFn: api.createTask,
    onSuccess: async () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['tasks'] }),
      queryClient.invalidateQueries({ queryKey: ['projects'] }),
    ]),
  })
  const generateTasksMutation = useMutation({
    mutationFn: api.generateTasks,
    onSuccess: async () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['tasks'] }),
      queryClient.invalidateQueries({ queryKey: ['projects'] }),
    ]),
  })
  const updateStatusMutation = useMutation({
    mutationFn: ({ taskId, status }: { taskId: string; status: string }) =>
      api.updateTaskStatus(taskId, status),
    onSuccess: async () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['tasks'] }),
      queryClient.invalidateQueries({ queryKey: ['projects'] }),
    ]),
  })
  const createWorkLogMutation = useMutation({
    mutationFn: api.createWorkLog,
    onSuccess: async () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['worklogs'] }),
      queryClient.invalidateQueries({ queryKey: ['projects'] }),
    ]),
  })

  const submitTask = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    const assigneeId = String(values.get('assignee_id'))
    const dueDate = String(values.get('due_date'))
    createTaskMutation.mutate(
      {
        project_id: String(values.get('project_id')),
        assignee_id: assigneeId || undefined,
        title: String(values.get('title')).trim(),
        description: String(values.get('description')).trim() || undefined,
        priority: String(values.get('priority')),
        estimated_hours: Number(values.get('estimated_hours')),
        due_date: dueDate || undefined,
      },
      { onSuccess: () => form.reset() },
    )
  }

  const submitWorkLog = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    createWorkLogMutation.mutate(
      {
        task_id: String(values.get('task_id')),
        employee_id: String(values.get('employee_id')),
        work_date: String(values.get('work_date')),
        hours: Number(values.get('hours')),
        summary: String(values.get('summary')).trim(),
        blocker: String(values.get('blocker')).trim() || undefined,
      },
      { onSuccess: () => form.reset() },
    )
  }

  const projectNames = new Map(projects.data?.map((project) => [project.id, project.name]))
  const employeeNames = new Map(employees.data?.map((employee) => [employee.id, employee.full_name]))
  const taskNames = new Map(tasks.data?.map((task) => [task.id, task.title]))

  return (
    <section className="space-y-6">
      <header>
        <p className="text-sm text-cyan-700 dark:text-cyan-300">Manager workspace</p>
        <h1 className="mt-1 text-2xl font-semibold">Tasks and work tracking</h1>
        <p className="mt-1 text-sm text-slate-500">Create tasks, track progress, and record employee work hours.</p>
      </header>

      <div className="grid gap-6 xl:grid-cols-2">
        <article className={panelClass}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-semibold">Create a task</h2>
              <p className="mt-1 text-sm text-slate-500">Or generate tasks from a project’s analyzed modules.</p>
            </div>
          </div>
          <form onSubmit={submitTask} className="mt-4 grid gap-3 sm:grid-cols-2">
            <label className="text-sm sm:col-span-2">Project
              <select name="project_id" required defaultValue="" className={fieldClass}>
                <option value="" disabled>Select project</option>
                {projects.data?.map((project) => (
                  <option key={project.id} value={project.id}>{project.name}</option>
                ))}
              </select>
            </label>
            <label className="text-sm sm:col-span-2">Task title
              <input name="title" required minLength={2} maxLength={255} className={fieldClass} />
            </label>
            <label className="text-sm sm:col-span-2">Description
              <textarea name="description" rows={3} className={fieldClass} />
            </label>
            <label className="text-sm">Assignee
              <select name="assignee_id" defaultValue="" className={fieldClass}>
                <option value="">Unassigned</option>
                {employees.data?.map((employee) => (
                  <option key={employee.id} value={employee.id}>{employee.full_name}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">Priority
              <select name="priority" defaultValue="medium" className={fieldClass}>
                {['low', 'medium', 'high', 'critical'].map((priority) => (
                  <option key={priority} value={priority}>{priority}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">Estimate (hours)
              <input name="estimated_hours" type="number" min="0" step="0.5" defaultValue="0" className={fieldClass} />
            </label>
            <label className="text-sm">Due date
              <input name="due_date" type="date" className={fieldClass} />
            </label>
            <div className="sm:col-span-2">
              <button className={buttonClass} disabled={createTaskMutation.isPending || !projects.data?.length}>
                {createTaskMutation.isPending ? 'Creating…' : 'Create task'}
              </button>
              {!projects.isLoading && !projects.data?.length && (
                <p className="mt-2 text-sm text-slate-500">Create a project first to add tasks.</p>
              )}
              <ErrorMessage error={createTaskMutation.error} />
            </div>
          </form>

          <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-800">
            <h3 className="text-sm font-medium">Generate module tasks</h3>
            <form
              className="mt-3 flex flex-wrap items-end gap-3"
              onSubmit={(event) => {
                event.preventDefault()
                const formData = new FormData(event.currentTarget)
                generateTasksMutation.mutate(String(formData.get('generate_project_id')))
              }}
            >
              <label className="min-w-48 flex-1 text-sm">Project
                <select name="generate_project_id" required defaultValue="" className={fieldClass}>
                  <option value="" disabled>Select project</option>
                  {projects.data?.map((project) => (
                    <option key={project.id} value={project.id}>{project.name}</option>
                  ))}
                </select>
              </label>
              <button className={buttonClass} disabled={generateTasksMutation.isPending || !projects.data?.length}>
                {generateTasksMutation.isPending ? 'Generating…' : 'Generate tasks'}
              </button>
            </form>
            {generateTasksMutation.isSuccess && (
              <p role="status" className="mt-3 text-sm text-emerald-700 dark:text-emerald-300">
                Created {generateTasksMutation.data.length} task{generateTasksMutation.data.length === 1 ? '' : 's'}.
                {generateTasksMutation.data.length === 0 ? ' All project modules already have tasks, or this project has no modules.' : ''}
              </p>
            )}
            <ErrorMessage error={generateTasksMutation.error} />
          </div>
        </article>

        <article className={panelClass}>
          <h2 className="font-semibold">Log work</h2>
          <p className="mt-1 text-sm text-slate-500">Record hours and note progress or blockers for a task.</p>
          <form onSubmit={submitWorkLog} className="mt-4 grid gap-3 sm:grid-cols-2">
            <label className="text-sm sm:col-span-2">Task
              <select name="task_id" required defaultValue="" className={fieldClass}>
                <option value="" disabled>Select task</option>
                {tasks.data?.map((task) => (
                  <option key={task.id} value={task.id}>{task.title}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">Employee
              <select name="employee_id" required defaultValue="" className={fieldClass}>
                <option value="" disabled>Select employee</option>
                {employees.data?.map((employee) => (
                  <option key={employee.id} value={employee.id}>{employee.full_name}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">Work date
              <input name="work_date" type="date" required defaultValue={localDateValue()} className={fieldClass} />
            </label>
            <label className="text-sm">Hours worked
              <input name="hours" type="number" min="0.1" max="24" step="0.1" required className={fieldClass} />
            </label>
            <label className="text-sm sm:col-span-2">Work summary
              <textarea name="summary" required minLength={2} rows={3} className={fieldClass} />
            </label>
            <label className="text-sm sm:col-span-2">Blocker (optional)
              <textarea name="blocker" rows={2} className={fieldClass} />
            </label>
            <div className="sm:col-span-2">
              <button
                className={buttonClass}
                disabled={createWorkLogMutation.isPending || !tasks.data?.length || !employees.data?.length}
              >
                {createWorkLogMutation.isPending ? 'Saving…' : 'Save work log'}
              </button>
              <ErrorMessage error={createWorkLogMutation.error} />
            </div>
          </form>
        </article>
      </div>

      <article className={panelClass}>
        <h2 className="font-semibold">Task board</h2>
        {tasks.isLoading && <p className="mt-3 text-sm text-slate-500">Loading tasks…</p>}
        <ErrorMessage error={tasks.error} />
        <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
          {tasks.data?.map((task) => (
            <li key={task.id} className="py-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium">{task.title}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {projectNames.get(task.project_id) || 'Unknown project'} · {employeeNames.get(task.assignee_id || '') || 'Unassigned'} · {task.priority} priority · {task.estimated_hours} hours
                    {task.due_date ? ` · Due ${task.due_date}` : ''}
                  </p>
                  {task.description && <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{task.description}</p>}
                </div>
                <label className="text-xs text-slate-500">Status
                  <select
                    aria-label={`Status for ${task.title}`}
                    value={task.status}
                    onChange={(event) => updateStatusMutation.mutate({ taskId: task.id, status: event.target.value })}
                    disabled={updateStatusMutation.isPending}
                    className={`${fieldClass} mt-1 min-w-36`}
                  >
                    {taskStatuses.map((status) => (
                      <option key={status} value={status}>{status.replaceAll('_', ' ')}</option>
                    ))}
                  </select>
                </label>
              </div>
            </li>
          ))}
          {tasks.data?.length === 0 && <li className="py-3 text-sm text-slate-500">No tasks yet.</li>}
        </ul>
        <ErrorMessage error={updateStatusMutation.error} />
      </article>

      <article className={panelClass}>
        <h2 className="font-semibold">Work log history</h2>
        {workLogs.isLoading && <p className="mt-3 text-sm text-slate-500">Loading work logs…</p>}
        <ErrorMessage error={workLogs.error} />
        <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
          {workLogs.data?.map((log) => (
            <li key={log.id} className="py-3">
              <div className="flex flex-wrap justify-between gap-2">
                <p className="font-medium">{taskNames.get(log.task_id) || 'Task'} · {log.hours} hours</p>
                <p className="text-xs text-slate-500">{employeeNames.get(log.employee_id) || 'Employee'} · {log.work_date}</p>
              </div>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{log.summary}</p>
              {log.blocker && <p className="mt-1 text-sm text-amber-700 dark:text-amber-300">Blocker: {log.blocker}</p>}
            </li>
          ))}
          {workLogs.data?.length === 0 && <li className="py-3 text-sm text-slate-500">No work logged yet.</li>}
        </ul>
      </article>
    </section>
  )
}
