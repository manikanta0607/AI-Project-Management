import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api } from '../services/api'

const fieldClass =
  'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-950'
const buttonClass =
  'rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-60'
const panelClass =
  'rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900'

function ErrorMessage({ error }: { error: Error | null | undefined }) {
  if (!error) return null
  return (
    <p role="alert" className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-300">
      {error.message}
    </p>
  )
}

function localDateValue(offsetDays = 0) {
  const date = new Date()
  date.setDate(date.getDate() + offsetDays)
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset())
  return date.toISOString().slice(0, 10)
}

function parseSkills(value: string) {
  return [...new Set(value.split(',').map((skill) => skill.trim()).filter(Boolean))]
}

export function AllocationsDashboard() {
  const queryClient = useQueryClient()
  const projects = useQuery({ queryKey: ['projects'], queryFn: api.listProjects })
  const [projectId, setProjectId] = useState('')
  const [skillsText, setSkillsText] = useState('')
  const [totalHours, setTotalHours] = useState('')
  const [startDate, setStartDate] = useState(localDateValue())
  const [endDate, setEndDate] = useState(localDateValue(14))
  const [maxTeamSize, setMaxTeamSize] = useState('8')
  const allocations = useQuery({
    queryKey: ['project-allocations', projectId],
    queryFn: () => api.listProjectAllocations(projectId),
    enabled: Boolean(projectId),
  })

  const matchMutation = useMutation({ mutationFn: api.matchEmployees })
  const optimizeMutation = useMutation({
    mutationFn: api.optimizeAllocations,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['project-allocations', projectId] }),
  })
  const approveMutation = useMutation({
    mutationFn: api.approveProjectAllocations,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['project-allocations', projectId] }),
  })

  const selectedProject = projects.data?.find((project) => project.id === projectId)

  const submitMatches = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    matchMutation.mutate(parseSkills(skillsText))
  }

  const submitOptimization = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    optimizeMutation.reset()
    matchMutation.reset()
    optimizeMutation.mutate({
      project_id: projectId,
      required_skills: parseSkills(skillsText),
      total_hours: Number(totalHours),
      start_date: startDate,
      end_date: endDate,
      max_team_size: Number(maxTeamSize),
    })
  }

  return (
    <section className="space-y-6">
      <header>
        <p className="text-sm text-cyan-700 dark:text-cyan-300">Manager workspace</p>
        <h1 className="mt-1 text-2xl font-semibold">Team matching and allocations</h1>
        <p className="mt-1 text-sm text-slate-500">Find skill matches and create a draft staffing plan for a project.</p>
      </header>

      <article className={panelClass}>
        <form onSubmit={submitMatches} className="grid gap-4 md:grid-cols-2">
          <label className="text-sm">Project
            <select
              required
              value={projectId}
              onChange={(event) => {
                const nextProjectId = event.target.value
                setProjectId(nextProjectId)
                const estimate = projects.data?.find((project) => project.id === nextProjectId)?.estimated_hours
                setTotalHours(estimate ? String(estimate) : '')
                optimizeMutation.reset()
                approveMutation.reset()
              }}
              className={fieldClass}
            >
              <option value="" disabled>Select project</option>
              {projects.data?.map((project) => (
                <option key={project.id} value={project.id}>{project.name}</option>
              ))}
            </select>
          </label>
          <label className="text-sm">Required skills
            <input
              value={skillsText}
              onChange={(event) => {
                setSkillsText(event.target.value)
                matchMutation.reset()
                optimizeMutation.reset()
              }}
              className={fieldClass}
              placeholder="Python, React, PostgreSQL"
            />
            <span className="mt-1 block text-xs text-slate-500">Comma-separated; leave blank to rank against general experience and availability.</span>
          </label>
          <div className="md:col-span-2">
            <button type="submit" className={buttonClass} disabled={matchMutation.isPending || !projectId}>
              {matchMutation.isPending ? 'Finding matches…' : 'Find matching employees'}
            </button>
            <ErrorMessage error={projects.error} />
            <ErrorMessage error={matchMutation.error} />
          </div>
        </form>

        {matchMutation.data && (
          <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-800">
            <h2 className="font-semibold">Employee matches</h2>
            <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
              {matchMutation.data.map((match) => (
                <li key={match.employee_id} className="py-3">
                  <div className="flex flex-wrap justify-between gap-2">
                    <p className="font-medium">{match.full_name} <span className="text-xs font-normal text-slate-500">({match.employee_code})</span></p>
                    <p className="text-sm text-cyan-700 dark:text-cyan-300">Score {match.score}/100</p>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">{match.rationale}</p>
                  {match.matched_skills.length > 0 && (
                    <p className="mt-1 text-xs text-emerald-700 dark:text-emerald-300">Matched: {match.matched_skills.join(', ')}</p>
                  )}
                  {match.missing_skills.length > 0 && (
                    <p className="mt-1 text-xs text-amber-700 dark:text-amber-300">Missing: {match.missing_skills.join(', ')}</p>
                  )}
                </li>
              ))}
              {matchMutation.data.length === 0 && <li className="py-3 text-sm text-slate-500">No employees are available to match.</li>}
            </ul>
          </div>
        )}
      </article>

      <div className="grid gap-6 xl:grid-cols-2">
        <article className={panelClass}>
          <h2 className="font-semibold">Optimize team allocation</h2>
          <p className="mt-1 text-sm text-slate-500">Create an unapproved allocation plan based on required skills and employee capacity.</p>
          <form onSubmit={submitOptimization} className="mt-4 grid gap-3 sm:grid-cols-2">
            <label className="text-sm sm:col-span-2">Project
              <select
                required
                value={projectId}
                onChange={(event) => {
                  const nextProjectId = event.target.value
                  setProjectId(nextProjectId)
                  const estimate = projects.data?.find((project) => project.id === nextProjectId)?.estimated_hours
                  setTotalHours(estimate ? String(estimate) : '')
                  optimizeMutation.reset()
                  approveMutation.reset()
                }}
                className={fieldClass}
              >
                <option value="" disabled>Select project</option>
                {projects.data?.map((project) => (
                  <option key={project.id} value={project.id}>{project.name}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">Total hours
              <input
                required
                type="number"
                min="0.1"
                step="0.5"
                value={totalHours}
                onChange={(event) => setTotalHours(event.target.value)}
                className={fieldClass}
              />
            </label>
            <label className="text-sm">Maximum team size
              <input
                required
                type="number"
                min="1"
                max="100"
                value={maxTeamSize}
                onChange={(event) => setMaxTeamSize(event.target.value)}
                className={fieldClass}
              />
            </label>
            <label className="text-sm">Start date
              <input required type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} className={fieldClass} />
            </label>
            <label className="text-sm">End date
              <input required type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} className={fieldClass} />
            </label>
            <p className="text-xs text-slate-500 sm:col-span-2">
              Skills used: {parseSkills(skillsText).length ? parseSkills(skillsText).join(', ') : 'None specified'}
            </p>
            <div className="sm:col-span-2">
              <button className={buttonClass} disabled={optimizeMutation.isPending || !projectId}>
                {optimizeMutation.isPending ? 'Optimizing…' : 'Optimize and save allocation plan'}
              </button>
              <ErrorMessage error={optimizeMutation.error} />
            </div>
          </form>
          {optimizeMutation.data && (
            <div className="mt-4 rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-800 dark:text-emerald-200">
              Saved a draft allocation for {optimizeMutation.data.length} employee{optimizeMutation.data.length === 1 ? '' : 's'}.
            </div>
          )}
        </article>

        <article className={panelClass}>
          <h2 className="font-semibold">Saved allocation plan</h2>
          <p className="mt-1 text-sm text-slate-500">
            {selectedProject ? selectedProject.name : 'Select a project to view its active allocations.'}
          </p>
          {allocations.data?.some((allocation) => !allocation.approved) && (
            <div className="mt-3 rounded-lg bg-cyan-500/10 p-3">
              <p className="text-sm text-slate-700 dark:text-slate-200">
                Review the allocation details before approval. Approved allocations cannot be overwritten by an overlapping optimization.
              </p>
              <button
                type="button"
                className={`${buttonClass} mt-3`}
                disabled={approveMutation.isPending}
                onClick={() => approveMutation.mutate(projectId)}
              >
                {approveMutation.isPending ? 'Approving…' : 'Approve allocation plan'}
              </button>
            </div>
          )}
          {approveMutation.data && (
            <p role="status" className="mt-3 text-sm text-emerald-700 dark:text-emerald-300">
              Approved allocations for {approveMutation.data.length} employee{approveMutation.data.length === 1 ? '' : 's'}.
            </p>
          )}
          <ErrorMessage error={approveMutation.error} />
          {allocations.isLoading && projectId && <p className="mt-3 text-sm text-slate-500">Loading allocations…</p>}
          <ErrorMessage error={allocations.error} />
          <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
            {allocations.data?.map((allocation) => (
              <li key={allocation.id} className="py-3">
                <div className="flex flex-wrap justify-between gap-2">
                  <p className="font-medium">{allocation.full_name} <span className="text-xs font-normal text-slate-500">({allocation.employee_code})</span></p>
                  <p className="text-xs text-slate-500">{allocation.approved ? 'Approved' : 'Draft'}</p>
                </div>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
                  {allocation.allocated_hours} hours total · {allocation.weekly_hours} hours/week
                </p>
                <p className="mt-1 text-xs text-slate-500">{allocation.start_date} to {allocation.end_date}</p>
              </li>
            ))}
            {allocations.data?.length === 0 && <li className="py-3 text-sm text-slate-500">No active allocations for this project.</li>}
          </ul>
        </article>
      </div>
    </section>
  )
}
