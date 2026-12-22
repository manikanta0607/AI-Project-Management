import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api, type Project, type ProjectAnalysisResult } from '../services/api'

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

function AnalysisList({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null
  return (
    <div>
      <h3 className="text-sm font-medium">{title}</h3>
      <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-slate-600 dark:text-slate-300">
        {items.map((item, index) => <li key={`${title}-${index}`}>{item}</li>)}
      </ul>
    </div>
  )
}

function csvCell(value: string | number) {
  const text = String(value)
  const safeText = /^[\t\r\n ]*[=+\-@]/.test(text) ? `'${text}` : text
  return `"${safeText.replaceAll('"', '""')}"`
}

function downloadProjectReport(projects: Project[]) {
  const rows = [
    [
      'Project name',
      'Client',
      'Status',
      'Approval',
      'Complexity',
      'Estimated project hours',
      'Progress percent',
      'Active tasks',
      'Completed',
      'To do',
      'In progress',
      'In review',
      'Blocked',
      'Unassigned',
      'Cancelled',
      'Logged hours',
    ],
    ...projects.map((project) => [
      project.name,
      project.client_name || '',
      project.status,
      project.approved ? 'Approved' : 'Draft',
      project.complexity || '',
      project.estimated_hours ?? '',
      project.total_tasks ? Math.round((project.completed_tasks / project.total_tasks) * 100) : 0,
      project.total_tasks,
      project.completed_tasks,
      project.todo_tasks,
      project.in_progress_tasks,
      project.in_review_tasks,
      project.blocked_tasks,
      project.unassigned_tasks,
      project.cancelled_tasks,
      project.logged_hours,
    ]),
  ]
  const csv = rows.map((row) => row.map(csvCell).join(',')).join('\r\n')
  const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `taskpilot-project-report-${new Date().toISOString().slice(0, 10)}.csv`
  document.body.append(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function ProjectsDashboard() {
  const queryClient = useQueryClient()
  const clients = useQuery({ queryKey: ['clients'], queryFn: api.listClients })
  const projects = useQuery({ queryKey: ['projects'], queryFn: api.listProjects })
  const [projectName, setProjectName] = useState('')
  const [clientId, setClientId] = useState('')
  const [sourceText, setSourceText] = useState('')
  const [analysisResult, setAnalysisResult] = useState<ProjectAnalysisResult | null>(null)

  const analysisMutation = useMutation({
    mutationFn: api.analyzeRequirements,
    onSuccess: setAnalysisResult,
  })
  const createProjectMutation = useMutation({
    mutationFn: api.createProjectFromAnalysis,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['projects'] })
      setAnalysisResult(null)
      setProjectName('')
      setClientId('')
      setSourceText('')
    },
  })
  const approveProjectMutation = useMutation({
    mutationFn: api.approveProject,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['projects'] }),
  })

  const submitAnalysis = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setAnalysisResult(null)
    createProjectMutation.reset()
    analysisMutation.mutate(sourceText.trim())
  }

  const createProject = () => {
    if (!analysisResult) return
    createProjectMutation.mutate({
      name: projectName.trim(),
      source_text: sourceText.trim(),
      client_id: clientId || undefined,
      analysis: analysisResult.analysis,
    })
  }

  const analysis = analysisResult?.analysis

  return (
    <section className="space-y-6">
      <header>
        <p className="text-sm text-cyan-700 dark:text-cyan-300">Manager workspace</p>
        <h1 className="mt-1 text-2xl font-semibold">Projects</h1>
        <p className="mt-1 text-sm text-slate-500">Analyze client requirements, review scope, and track delivery progress.</p>
      </header>

      <article className={panelClass}>
        <h2 className="font-semibold">Start from requirements</h2>
        <form onSubmit={submitAnalysis} className="mt-4 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="text-sm">Project name
              <input
                required
                maxLength={255}
                value={projectName}
                onChange={(event) => setProjectName(event.target.value)}
                className={fieldClass}
                placeholder="e.g. Customer service portal"
              />
            </label>
            <label className="text-sm">Client
              <select value={clientId} onChange={(event) => setClientId(event.target.value)} className={fieldClass}>
                <option value="">No client selected</option>
                {clients.data?.map((client) => (
                  <option key={client.id} value={client.id}>{client.name}</option>
                ))}
              </select>
            </label>
          </div>
          <ErrorMessage error={clients.error} />
          <label className="block text-sm">Client requirements
            <textarea
              required
              minLength={1}
              maxLength={50000}
              rows={8}
              value={sourceText}
              onChange={(event) => {
                setSourceText(event.target.value)
                setAnalysisResult(null)
                createProjectMutation.reset()
              }}
              className={fieldClass}
              placeholder="Describe the goals, features, users, constraints, timeline, and any technical requirements."
            />
          </label>
          <button className={buttonClass} disabled={analysisMutation.isPending || !sourceText.trim()}>
            {analysisMutation.isPending ? 'Analyzing…' : 'Analyze requirements'}
          </button>
          <ErrorMessage error={analysisMutation.error} />
        </form>

        {analysis && (
          <div className="mt-6 space-y-5 border-t border-slate-200 pt-5 dark:border-slate-800">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold">Analysis review</h2>
                <p className="mt-1 text-sm text-slate-500">
                  Source: {analysisResult.source === 'ai-provider' ? 'Configured AI provider' : 'Deterministic fallback (not an AI-provider response)'}
                </p>
              </div>
              <div className="text-sm">
                <p><span className="text-slate-500">Complexity:</span> {analysis.complexity}</p>
                <p><span className="text-slate-500">Estimate:</span> {analysis.estimated_hours} hours</p>
              </div>
            </div>
            <p className="text-sm">{analysis.objective}</p>
            <div className="grid gap-5 md:grid-cols-2">
              <AnalysisList title="Functional requirements" items={analysis.functional_requirements} />
              <AnalysisList title="Non-functional requirements" items={analysis.non_functional_requirements} />
              <AnalysisList title="Required skills" items={analysis.required_skills} />
              <AnalysisList title="Suggested roles" items={analysis.required_roles} />
              <AnalysisList title="Clarification questions" items={analysis.clarification_questions} />
              <AnalysisList title="Missing details" items={analysis.missing_requirements} />
              <AnalysisList title="Assumptions" items={analysis.assumptions} />
            </div>
            {analysis.modules.length > 0 && (
              <div>
                <h3 className="text-sm font-medium">Suggested modules</h3>
                <ul className="mt-2 divide-y divide-slate-200 dark:divide-slate-800">
                  {analysis.modules.map((module) => (
                    <li key={module.name} className="py-2">
                      <div className="flex flex-wrap justify-between gap-2 text-sm">
                        <span className="font-medium">{module.name}</span>
                        <span className="text-slate-500">{module.estimated_hours} hours</span>
                      </div>
                      <p className="mt-1 text-sm text-slate-500">{module.description}</p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {analysis.risks.length > 0 && (
              <div>
                <h3 className="text-sm font-medium">Risks and mitigations</h3>
                <ul className="mt-2 space-y-2">
                  {analysis.risks.map((risk, index) => (
                    <li key={`${risk.description}-${index}`} className="rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800">
                      <p><span className="font-medium">{risk.severity}:</span> {risk.description}</p>
                      <p className="mt-1 text-slate-500">Mitigation: {risk.mitigation}</p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <ErrorMessage error={createProjectMutation.error} />
            <button
              type="button"
              className={buttonClass}
              disabled={createProjectMutation.isPending || !projectName.trim()}
              onClick={createProject}
            >
              {createProjectMutation.isPending ? 'Creating draft…' : 'Create draft project'}
            </button>
          </div>
        )}
      </article>

      <article className={panelClass}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-semibold">Project directory</h2>
          <button
            type="button"
            className={buttonClass}
            disabled={projects.isLoading || !projects.data?.length}
            onClick={() => projects.data && downloadProjectReport(projects.data)}
          >
            Export project report (CSV)
          </button>
        </div>
        {projects.isLoading && <p className="mt-3 text-sm text-slate-500">Loading projects…</p>}
        <ErrorMessage error={projects.error} />
        <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800">
          {projects.data?.map((project) => {
            const progress = project.total_tasks
              ? Math.round((project.completed_tasks / project.total_tasks) * 100)
              : 0
            return (
              <li key={project.id} className="py-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="font-medium">{project.name}</p>
                    <p className="mt-1 text-xs text-slate-500">{project.client_name || 'No client'} · {project.status}</p>
                  </div>
                  <div className="text-right text-xs text-slate-500">
                    <p>{project.complexity || 'Not estimated'} · {project.estimated_hours ?? '—'} estimated hours</p>
                    <p>{project.approved ? 'Approved' : 'Approval pending'}</p>
                    {!project.approved && project.status === 'draft' && (
                      <button
                        type="button"
                        className={`${buttonClass} mt-2`}
                        disabled={approveProjectMutation.isPending}
                        onClick={() => approveProjectMutation.mutate(project.id)}
                      >
                        {approveProjectMutation.isPending ? 'Approving…' : 'Approve project'}
                      </button>
                    )}
                  </div>
                </div>
                {project.objective && <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{project.objective}</p>}
                <div className="mt-4 space-y-2" aria-label={`${project.name} delivery progress`}>
                  <div className="flex flex-wrap justify-between gap-2 text-xs">
                    <span className="font-medium">Task completion</span>
                    <span className="text-slate-500">
                      {project.total_tasks
                        ? `${project.completed_tasks}/${project.total_tasks} complete · ${progress}%`
                        : 'No active tasks yet'}
                    </span>
                  </div>
                  {project.total_tasks > 0 && (
                    <div
                      role="progressbar"
                      aria-label={`${project.name} task completion`}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-valuenow={progress}
                      className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800"
                    >
                      <div className="h-full rounded-full bg-cyan-500" style={{ width: `${progress}%` }} />
                    </div>
                  )}
                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
                    <span>{project.todo_tasks} to do</span>
                    <span>{project.in_progress_tasks} in progress</span>
                    <span>{project.in_review_tasks} in review</span>
                    <span>{project.blocked_tasks} blocked</span>
                    <span>{project.unassigned_tasks} unassigned</span>
                    {project.cancelled_tasks > 0 && <span>{project.cancelled_tasks} cancelled</span>}
                    <span>{project.logged_hours} hours logged</span>
                  </div>
                </div>
              </li>
            )
          })}
          {projects.data?.length === 0 && (
            <li className="py-3 text-sm text-slate-500">No projects yet. Analyze a requirement above to create a draft.</li>
          )}
        </ul>
        <ErrorMessage error={approveProjectMutation.error} />
      </article>
    </section>
  )
}
