import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Building2, BriefcaseBusiness, Users, Wrench } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { api, type Employee } from '../services/api'

const fieldClass =
  'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-950'
const buttonClass =
  'rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-60'
const panelClass =
  'rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900'

const commonSoftwareAndItDepartments = [
  'Software Engineering',
  'Frontend Engineering',
  'Backend Engineering',
  'Full-Stack Engineering',
  'Mobile Application Development',
  'Quality Assurance & Test Automation',
  'DevOps & Platform Engineering',
  'Cloud Engineering',
  'Site Reliability Engineering',
  'Data Engineering',
  'AI & Machine Learning',
  'Cybersecurity Engineering',
  'IT Operations & Support',
  'IT Service Desk',
  'Network & Infrastructure',
  'Systems & Endpoint Administration',
  'Database Administration',
  'Identity & Access Management',
  'Enterprise Applications',
  'IT Governance & Compliance',
]

const commonSoftwareAndItSkills = [
  'Python', 'Java', 'JavaScript', 'TypeScript', 'C#', 'C++', 'C', 'Go', 'Rust',
  'Ruby', 'PHP', 'Swift', 'Kotlin', 'Dart', 'Scala', 'R', 'SQL', 'Bash',
  'PowerShell', 'HTML', 'CSS',
  'React', 'Angular', 'Vue.js', 'Svelte', 'Next.js', 'Nuxt.js', 'Remix',
  'Tailwind CSS', 'Bootstrap', 'Web Accessibility', 'Responsive Web Design',
  'Browser APIs',
  'Node.js', 'Express.js', 'NestJS', 'Django', 'FastAPI', 'Flask', 'Spring Boot',
  'ASP.NET Core', 'Laravel', 'Ruby on Rails', 'REST API Development',
  'GraphQL', 'gRPC', 'Microservices', 'API Design', 'OAuth 2.0',
  'PostgreSQL', 'MySQL', 'Microsoft SQL Server', 'Oracle Database', 'SQLite',
  'MongoDB', 'Redis', 'Elasticsearch', 'Amazon DynamoDB', 'Apache Cassandra',
  'Apache Kafka', 'RabbitMQ', 'ETL', 'dbt', 'Apache Spark', 'Apache Airflow',
  'Snowflake', 'Google BigQuery', 'Databricks',
  'Android Development', 'iOS Development', 'React Native', 'Flutter',
  'SwiftUI', 'Jetpack Compose', 'Mobile UX',
  'Unit Testing', 'Integration Testing', 'End-to-End Testing', 'Playwright',
  'Cypress', 'Selenium', 'Jest', 'Vitest', 'pytest', 'JUnit',
  'Performance Testing', 'Test Automation',
  'Git', 'GitHub', 'GitLab', 'Docker', 'Kubernetes', 'Helm', 'Terraform',
  'Ansible', 'Jenkins', 'GitHub Actions', 'GitLab CI/CD', 'Azure DevOps',
  'Linux Administration', 'Nginx', 'Apache HTTP Server', 'Amazon Web Services',
  'Microsoft Azure', 'Google Cloud Platform', 'Serverless Architecture',
  'Observability', 'Prometheus', 'Grafana', 'OpenTelemetry', 'Log Management',
  'Secure Coding', 'OWASP', 'Application Security', 'Threat Modeling',
  'Vulnerability Management', 'Identity and Access Management', 'Single Sign-On',
  'SAML', 'Encryption', 'Security Operations', 'SIEM', 'Incident Response',
  'ISO 27001', 'SOC 2',
  'Windows Server', 'Active Directory', 'Microsoft Entra ID', 'Group Policy',
  'Microsoft Intune', 'Microsoft Configuration Manager', 'ServiceNow', 'ITIL',
  'IT Help Desk', 'Technical Support', 'IT Troubleshooting',
  'Network Administration', 'TCP/IP', 'DNS', 'DHCP', 'Network Routing',
  'Network Switching', 'VPN', 'Firewall Administration', 'Wireless Networking',
  'Virtualization', 'VMware vSphere', 'Microsoft Hyper-V', 'Backup and Recovery',
  'Disaster Recovery', 'Endpoint Management', 'Mobile Device Management',
  'Storage Administration',
  'Agile', 'Scrum', 'Kanban', 'Software Development Lifecycle', 'Code Review',
  'Software Architecture', 'Systems Design', 'Technical Documentation',
]

function ErrorMessage({ error }: { error: Error | null | undefined }) {
  if (!error) return null
  return (
    <p role="alert" className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-300">
      {error.message}
    </p>
  )
}

function EmployeeRow({ employee }: { employee: Employee }) {
  const [copyMessage, setCopyMessage] = useState('')
  const invite = useMutation({ mutationFn: () => api.createEmployeeInvite(employee.id) })
  const skills = useQuery({
    queryKey: ['employee-skills', employee.id],
    queryFn: () => api.listEmployeeSkills(employee.id),
  })
  const inviteUrl = invite.data
    ? `${window.location.origin}/accept-invite?token=${encodeURIComponent(invite.data.token)}`
    : ''

  const copyInviteLink = async () => {
    setCopyMessage('')
    try {
      await navigator.clipboard.writeText(inviteUrl)
      setCopyMessage('Setup link copied.')
    } catch {
      setCopyMessage('Clipboard access was blocked. Select and copy the link above.')
    }
  }

  return (
    <li className="py-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="font-medium">{employee.full_name}</p>
          <p className="text-xs text-slate-500">{employee.employee_code} · {employee.email}</p>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs dark:bg-slate-800">
          {employee.weekly_capacity_hours} h/week
        </span>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {employee.has_account ? (
          <span className="text-xs text-emerald-700 dark:text-emerald-300">Account linked</span>
        ) : (
          <button
            type="button"
            className={buttonClass}
            disabled={invite.isPending}
            onClick={() => {
              setCopyMessage('')
              invite.mutate()
            }}
          >
            {invite.isPending ? 'Creating link…' : invite.data ? 'Create new setup link' : 'Create setup link'}
          </button>
        )}
      </div>
      <ErrorMessage error={invite.error} />
      {invite.data && (
        <div className="mt-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
          <p className="text-xs text-slate-600 dark:text-slate-300">
            Share this one-time link with {employee.email}. It expires {new Date(invite.data.expires_at).toLocaleString()}.
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            <input aria-label={`Setup link for ${employee.full_name}`} readOnly value={inviteUrl} className={`${fieldClass} min-w-64 flex-1`} />
            <button type="button" className={buttonClass} onClick={copyInviteLink}>Copy link</button>
          </div>
          {copyMessage && <p role="status" className="mt-2 text-xs text-slate-500">{copyMessage}</p>}
        </div>
      )}
      <p className="mt-2 text-xs text-slate-500">
        {skills.isLoading
          ? 'Loading skills…'
          : skills.error
            ? 'Could not load skills'
            : skills.data?.length
              ? skills.data.map((skill) => `${skill.skill_name} (${skill.proficiency})`).join(', ')
              : 'No skills assigned'}
      </p>
    </li>
  )
}

export function ManagerDashboard() {
  const queryClient = useQueryClient()
  const departments = useQuery({ queryKey: ['departments'], queryFn: api.listDepartments })
  const skills = useQuery({ queryKey: ['skills'], queryFn: api.listSkills })
  const employees = useQuery({ queryKey: ['employees'], queryFn: api.listEmployees })
  const clients = useQuery({ queryKey: ['clients'], queryFn: api.listClients })
  const analytics = useQuery({ queryKey: ['analytics-summary'], queryFn: api.analyticsSummary })

  const departmentMutation = useMutation({
    mutationFn: api.createDepartment,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['departments'] }),
  })
  const commonDepartmentsMutation = useMutation({
    mutationFn: api.createDepartmentsBulk,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['departments'] }),
  })
  const commonSkillsMutation = useMutation({
    mutationFn: api.createSkillsBulk,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['skills'] }),
  })
  const skillMutation = useMutation({
    mutationFn: api.createSkill,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['skills'] }),
  })
  const employeeMutation = useMutation({
    mutationFn: api.createEmployee,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['employees'] }),
  })
  const assignmentMutation = useMutation({
    mutationFn: ({ employeeId, skillId, proficiency, years }: {
      employeeId: string
      skillId: string
      proficiency: string
      years: number
    }) => api.assignEmployeeSkill(employeeId, {
      skill_id: skillId,
      proficiency,
      years_experience: years,
    }),
    onSuccess: (_result, variables) =>
      queryClient.invalidateQueries({ queryKey: ['employee-skills', variables.employeeId] }),
  })
  const clientMutation = useMutation({
    mutationFn: api.createClient,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['clients'] }),
  })

  const submitDepartment = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    departmentMutation.mutate(
      { name: String(values.get('name')).trim(), description: String(values.get('description')).trim() || undefined },
      { onSuccess: () => form.reset() },
    )
  }

  const submitSkill = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    skillMutation.mutate(
      { name: String(values.get('name')).trim(), category: String(values.get('category')) },
      { onSuccess: () => form.reset() },
    )
  }

  const submitEmployee = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    const departmentId = String(values.get('department_id'))
    employeeMutation.mutate(
      {
        employee_code: String(values.get('employee_code')).trim(),
        full_name: String(values.get('full_name')).trim(),
        email: String(values.get('email')).trim(),
        department_id: departmentId || undefined,
        years_experience: Number(values.get('years_experience')),
        weekly_capacity_hours: Number(values.get('weekly_capacity_hours')),
      },
      { onSuccess: () => form.reset() },
    )
  }

  const submitAssignment = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    assignmentMutation.mutate(
      {
        employeeId: String(values.get('employee_id')),
        skillId: String(values.get('skill_id')),
        proficiency: String(values.get('proficiency')),
        years: Number(values.get('years_experience')),
      },
      { onSuccess: () => form.reset() },
    )
  }

  const submitClient = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    clientMutation.mutate(
      {
        name: String(values.get('name')).trim(),
        contact_person: String(values.get('contact_person')).trim() || undefined,
        email: String(values.get('email')).trim() || undefined,
        phone: String(values.get('phone')).trim() || undefined,
        industry: String(values.get('industry')).trim() || undefined,
      },
      { onSuccess: () => form.reset() },
    )
  }

  return (
    <section className="space-y-6">
      <header>
        <p className="text-sm text-cyan-700 dark:text-cyan-300">Manager workspace</p>
        <h1 className="mt-1 text-2xl font-semibold">People and clients</h1>
        <p className="mt-1 text-sm text-slate-500">Manage your organization’s workforce records and skill profiles.</p>
      </header>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { label: 'Employees', value: employees.data?.length, icon: Users },
          { label: 'Departments', value: departments.data?.length, icon: Building2 },
          { label: 'Skills', value: skills.data?.length, icon: Wrench },
          { label: 'Clients', value: clients.data?.length, icon: BriefcaseBusiness },
        ].map(({ label, value, icon: Icon }) => (
          <article key={label} className={panelClass}>
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-sm">{label}</span>
              <Icon size={18} />
            </div>
            <p className="mt-3 text-2xl font-semibold">{value ?? '—'}</p>
          </article>
        ))}
      </div>

      <section className="space-y-3">
        <div>
          <h2 className="font-semibold">Organization activity</h2>
          <p className="mt-1 text-sm text-slate-500">Live project, workload, and delivery indicators.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {[
            { label: 'Projects', value: analytics.data?.project_count },
            { label: 'Open tasks', value: analytics.data?.open_task_count },
            { label: 'Blocked tasks', value: analytics.data?.blocked_task_count },
            { label: 'Hours logged', value: analytics.data?.work_logged_hours },
            { label: 'Active allocations', value: analytics.data?.active_allocation_count },
          ].map(({ label, value }) => (
            <article key={label} className={panelClass}>
              <p className="text-sm text-slate-500">{label}</p>
              <p className="mt-3 text-2xl font-semibold">{value ?? '—'}</p>
            </article>
          ))}
        </div>
        <ErrorMessage error={analytics.error} />
        {analytics.data?.risks.length ? (
          <div className="space-y-2" aria-label="Delivery risks">
            {analytics.data.risks.map((risk, index) => (
              <p key={`${risk.description}-${index}`} className="rounded-lg bg-amber-500/10 px-3 py-2 text-sm text-amber-800 dark:text-amber-200">
                <span className="font-semibold">{risk.severity}:</span> {risk.description}
              </p>
            ))}
          </div>
        ) : null}
      </section>

      <div className="grid gap-6 xl:grid-cols-2">
        <article className={panelClass}>
          <h2 className="font-semibold">Add employee</h2>
          <form onSubmit={submitEmployee} className="mt-4 grid gap-3 sm:grid-cols-2">
            <label className="text-sm">Employee ID
              <input name="employee_code" required maxLength={50} className={fieldClass} />
            </label>
            <label className="text-sm">Full name
              <input name="full_name" required minLength={2} className={fieldClass} />
            </label>
            <label className="text-sm">Work email
              <input name="email" type="email" required className={fieldClass} />
            </label>
            <label className="text-sm">Department
              <select name="department_id" defaultValue="" className={fieldClass}>
                <option value="">No department</option>
                {departments.data?.map((department) => (
                  <option key={department.id} value={department.id}>{department.name}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">Years’ experience
              <input name="years_experience" type="number" min="0" step="0.5" defaultValue="0" className={fieldClass} />
            </label>
            <label className="text-sm">Weekly capacity (hours)
              <input name="weekly_capacity_hours" type="number" min="1" max="168" defaultValue="40" className={fieldClass} />
            </label>
            <div className="sm:col-span-2">
              <button className={buttonClass} disabled={employeeMutation.isPending}>
                {employeeMutation.isPending ? 'Saving…' : 'Add employee'}
              </button>
              <ErrorMessage error={employeeMutation.error} />
            </div>
          </form>
          <div className="mt-6 border-t border-slate-200 pt-2 dark:border-slate-800">
            <h3 className="text-sm font-medium">Employee directory</h3>
            {employees.isLoading ? <p className="py-3 text-sm text-slate-500">Loading employees…</p> : null}
            <ErrorMessage error={employees.error} />
            <ul className="divide-y divide-slate-200 dark:divide-slate-800">
              {employees.data?.map((employee) => <EmployeeRow key={employee.id} employee={employee} />)}
              {employees.data?.length === 0 && <li className="py-3 text-sm text-slate-500">No employees added yet.</li>}
            </ul>
          </div>
        </article>

        <div className="space-y-6">
          <article className={panelClass}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="font-semibold">Skills and proficiency</h2>
                <p className="mt-1 text-sm text-slate-500">Add individually or load common software engineering and IT skills.</p>
              </div>
              <button
                type="button"
                className={buttonClass}
                disabled={commonSkillsMutation.isPending}
                onClick={() => commonSkillsMutation.mutate(commonSoftwareAndItSkills)}
              >
                {commonSkillsMutation.isPending ? 'Adding skills…' : 'Add common software & IT skills'}
              </button>
            </div>
            {commonSkillsMutation.data && (
              <p role="status" className="mt-3 text-sm text-emerald-700 dark:text-emerald-300">
                Added {commonSkillsMutation.data.created.length}; skipped {commonSkillsMutation.data.already_existing.length} already in your workspace.
              </p>
            )}
            <ErrorMessage error={commonSkillsMutation.error} />
            <form onSubmit={submitSkill} className="mt-4 flex flex-wrap items-end gap-3">
              <label className="min-w-40 flex-1 text-sm">Skill name
                <input name="name" required maxLength={255} className={fieldClass} />
              </label>
              <label className="min-w-36 text-sm">Category
                <select name="category" className={fieldClass}>
                  <option value="technical">Technical</option>
                  <option value="soft">Soft skill</option>
                </select>
              </label>
              <button className={buttonClass} disabled={skillMutation.isPending}>Add skill</button>
            </form>
            <ErrorMessage error={skillMutation.error} />
            <div className="mt-3 flex flex-wrap gap-2">
              {skills.data?.map((skill) => (
                <span key={skill.id} className="rounded-full bg-slate-100 px-3 py-1 text-xs dark:bg-slate-800">
                  {skill.name} · {skill.category}
                </span>
              ))}
              {skills.data?.length === 0 && <span className="text-sm text-slate-500">No skills added yet.</span>}
            </div>

            <form onSubmit={submitAssignment} className="mt-5 grid gap-3 border-t border-slate-200 pt-4 sm:grid-cols-2 dark:border-slate-800">
              <label className="text-sm">Employee
                <select name="employee_id" required defaultValue="" className={fieldClass}>
                  <option value="" disabled>Select employee</option>
                  {employees.data?.map((employee) => <option key={employee.id} value={employee.id}>{employee.full_name}</option>)}
                </select>
              </label>
              <label className="text-sm">Skill
                <select name="skill_id" required defaultValue="" className={fieldClass}>
                  <option value="" disabled>Select skill</option>
                  {skills.data?.map((skill) => <option key={skill.id} value={skill.id}>{skill.name}</option>)}
                </select>
              </label>
              <label className="text-sm">Proficiency
                <select name="proficiency" className={fieldClass}>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                  <option value="expert">Expert</option>
                </select>
              </label>
              <label className="text-sm">Years using skill
                <input name="years_experience" type="number" min="0" step="0.5" defaultValue="0" className={fieldClass} />
              </label>
              <div className="sm:col-span-2">
                <button className={buttonClass} disabled={assignmentMutation.isPending || !employees.data?.length || !skills.data?.length}>
                  {assignmentMutation.isPending ? 'Assigning…' : 'Assign skill to employee'}
                </button>
                <ErrorMessage error={assignmentMutation.error} />
              </div>
            </form>
          </article>

          <article className={panelClass}>
            <h2 className="font-semibold">Add client</h2>
            <form onSubmit={submitClient} className="mt-4 grid gap-3 sm:grid-cols-2">
              <label className="text-sm">Company name
                <input name="name" required minLength={2} className={fieldClass} />
              </label>
              <label className="text-sm">Contact person
                <input name="contact_person" className={fieldClass} />
              </label>
              <label className="text-sm">Email
                <input name="email" type="email" className={fieldClass} />
              </label>
              <label className="text-sm">Industry
                <input name="industry" className={fieldClass} />
              </label>
              <div className="sm:col-span-2">
                <button className={buttonClass} disabled={clientMutation.isPending}>
                  {clientMutation.isPending ? 'Saving…' : 'Add client'}
                </button>
                <ErrorMessage error={clientMutation.error} />
              </div>
            </form>
            <ul className="mt-4 divide-y divide-slate-200 dark:divide-slate-800">
              {clients.data?.map((client) => (
                <li key={client.id} className="py-3">
                  <p className="font-medium">{client.name}</p>
                  <p className="text-xs text-slate-500">{client.contact_person || 'No contact'} · {client.email || 'No email'}</p>
                </li>
              ))}
              {clients.data?.length === 0 && <li className="py-3 text-sm text-slate-500">No clients added yet.</li>}
            </ul>
            <ErrorMessage error={clients.error} />
          </article>
        </div>
      </div>

      <article className={panelClass}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-semibold">Departments</h2>
            <p className="mt-1 text-sm text-slate-500">Add individually or start with common software and IT teams.</p>
          </div>
          <button
            type="button"
            className={buttonClass}
            disabled={commonDepartmentsMutation.isPending}
            onClick={() => commonDepartmentsMutation.mutate(commonSoftwareAndItDepartments)}
          >
            {commonDepartmentsMutation.isPending ? 'Adding departments…' : 'Add common software & IT departments'}
          </button>
        </div>
        {commonDepartmentsMutation.data && (
          <p role="status" className="mt-3 text-sm text-emerald-700 dark:text-emerald-300">
            Added {commonDepartmentsMutation.data.created.length}; skipped {commonDepartmentsMutation.data.already_existing.length} already in your workspace.
          </p>
        )}
        <ErrorMessage error={commonDepartmentsMutation.error} />
        <form onSubmit={submitDepartment} className="mt-4 flex flex-wrap items-end gap-3">
          <label className="min-w-48 flex-1 text-sm">Department name
            <input name="name" required maxLength={255} className={fieldClass} />
          </label>
          <label className="min-w-48 flex-1 text-sm">Description
            <input name="description" className={fieldClass} />
          </label>
          <button className={buttonClass} disabled={departmentMutation.isPending}>
            {departmentMutation.isPending ? 'Saving…' : 'Add department'}
          </button>
        </form>
        <ErrorMessage error={departmentMutation.error} />
        <div className="mt-3 flex flex-wrap gap-2">
          {departments.data?.map((department) => (
            <span key={department.id} className="rounded-full bg-slate-100 px-3 py-1 text-xs dark:bg-slate-800">{department.name}</span>
          ))}
          {departments.data?.length === 0 && <span className="text-sm text-slate-500">No departments added yet.</span>}
        </div>
        <ErrorMessage error={departments.error} />
      </article>
    </section>
  )
}
