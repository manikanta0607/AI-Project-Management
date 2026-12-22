const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export type LoginPayload = {
  organization_slug: string
  email: string
  password: string
}

export type RegistrationPayload = {
  organization_name: string
  organization_slug: string
  billing_email?: string
  admin_full_name: string
  admin_email: string
  password: string
}

export type TokenResponse = {
  access_token: string
  refresh_token: string
  token_type: string
}

export type EmployeeInvite = {
  token: string
  expires_at: string
}

export type CurrentUser = {
  id: string
  organization_id: string
  email: string
  full_name: string
  is_super_admin: boolean
}

export type Department = {
  id: string
  name: string
  description: string | null
}

export type DepartmentBulkResult = {
  created: Department[]
  already_existing: string[]
}

export type Skill = {
  id: string
  name: string
  category: string
}

export type SkillBulkResult = {
  created: Skill[]
  already_existing: string[]
}

export type ProjectModuleAnalysis = {
  name: string
  description: string
  estimated_hours: number
}

export type ProjectRiskAnalysis = {
  description: string
  severity: string
  mitigation: string
}

export type ProjectAnalysis = {
  category: string
  objective: string
  functional_requirements: string[]
  non_functional_requirements: string[]
  required_skills: string[]
  required_roles: string[]
  modules: ProjectModuleAnalysis[]
  complexity: string
  estimated_hours: number
  dependencies: string[]
  milestones: string[]
  risks: ProjectRiskAnalysis[]
  missing_requirements: string[]
  assumptions: string[]
  clarification_questions: string[]
}

export type ProjectAnalysisResult = {
  source: string
  analysis: ProjectAnalysis
}

export type Project = {
  id: string
  name: string
  objective: string | null
  status: string
  complexity: string | null
  estimated_hours: number | null
  approved: boolean
  client_name: string | null
  total_tasks: number
  completed_tasks: number
  todo_tasks: number
  in_progress_tasks: number
  in_review_tasks: number
  blocked_tasks: number
  unassigned_tasks: number
  cancelled_tasks: number
  logged_hours: number
}

export type ProjectApproval = {
  id: string
  status: string
  approved: boolean
}

export type EmployeeMatch = {
  employee_id: string
  employee_code: string
  full_name: string
  score: number
  matched_skills: string[]
  missing_skills: string[]
  available_weekly_hours: number
  rationale: string
}

export type AllocationSuggestion = {
  employee_id: string
  employee_code: string
  full_name: string
  allocated_hours: number
  weekly_hours: number
  rationale: string
}

export type ProjectAllocation = AllocationSuggestion & {
  id: string
  project_id: string
  start_date: string
  end_date: string
  approved: boolean
}

export type AnalyticsSummary = {
  project_count: number
  open_task_count: number
  blocked_task_count: number
  work_logged_hours: number
  active_allocation_count: number
  risks: { severity: string; description: string }[]
}

export type Task = {
  id: string
  project_id: string
  assignee_id: string | null
  title: string
  description: string | null
  status: string
  priority: string
  estimated_hours: number
  due_date: string | null
}

export type WorkLog = {
  id: string
  task_id: string
  employee_id: string
  work_date: string
  hours: number
  summary: string
  blocker: string | null
}

export type Employee = {
  id: string
  employee_code: string
  full_name: string
  email: string
  employment_status: string
  weekly_capacity_hours: number
  has_account: boolean
}

export type EmployeeProfile = {
  id: string
  employee_code: string
  full_name: string
  email: string
  weekly_capacity_hours: number
}

export type Client = {
  id: string
  name: string
  contact_person: string | null
  email: string | null
  phone: string | null
  industry: string | null
}

export type EmployeeSkill = {
  id: string
  skill_id: string
  skill_name: string
  proficiency: string
  years_experience: number
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('taskpilot.access_token')
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    })
  } catch {
    throw new Error(`Cannot reach the API at ${API_URL}. Check that the backend is running.`)
  }

  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null)
    if (payload && typeof payload === 'object' && 'detail' in payload) {
      const detail = payload.detail
      if (typeof detail === 'string') {
        throw new Error(detail)
      }
      if (Array.isArray(detail)) {
        const messages = detail.flatMap((item: unknown) => {
          if (!item || typeof item !== 'object' || !('msg' in item)) {
            return []
          }
          const message = typeof item.msg === 'string' ? item.msg : ''
          const location = 'loc' in item && Array.isArray(item.loc) ? item.loc : []
          const field = location.at(-1)
          const label = typeof field === 'string'
            ? field.replaceAll('_', ' ').replace(/^./, (character) => character.toUpperCase())
            : ''
          return [label ? `${label}: ${message}` : message]
        })
        if (messages.length) {
          throw new Error(messages.join('; '))
        }
      }
    }
    throw new Error(`Request failed (${response.status}). Please check the details and try again.`)
  }

  return response.json() as Promise<T>
}

export const api = {
  register: (payload: RegistrationPayload) =>
    request<TokenResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  login: (payload: LoginPayload) =>
    request<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  acceptEmployeeInvite: (token: string, password: string) =>
    request<TokenResponse>('/api/v1/auth/employee-invites/accept', {
      method: 'POST',
      body: JSON.stringify({ token, password }),
    }),
  me: () => request<CurrentUser>('/api/v1/auth/me'),
  health: () => request<{ status: string; service: string }>('/api/v1/health'),
  analyticsSummary: () => request<AnalyticsSummary>('/api/v1/analytics/summary'),
  listDepartments: () => request<Department[]>('/api/v1/departments'),
  createDepartment: (payload: { name: string; description?: string }) =>
    request<Department>('/api/v1/departments', { method: 'POST', body: JSON.stringify(payload) }),
  createDepartmentsBulk: (names: string[]) =>
    request<DepartmentBulkResult>('/api/v1/departments/bulk', {
      method: 'POST',
      body: JSON.stringify({ names }),
    }),
  listSkills: () => request<Skill[]>('/api/v1/skills'),
  createSkill: (payload: { name: string; category: string }) =>
    request<Skill>('/api/v1/skills', { method: 'POST', body: JSON.stringify(payload) }),
  createSkillsBulk: (names: string[]) =>
    request<SkillBulkResult>('/api/v1/skills/bulk', {
      method: 'POST',
      body: JSON.stringify({ names }),
    }),
  analyzeRequirements: (text: string) =>
    request<ProjectAnalysisResult>('/api/v1/requirements/analyze-text', {
      method: 'POST',
      body: JSON.stringify({ text }),
    }),
  listProjects: () => request<Project[]>('/api/v1/requirements/projects'),
  approveProject: (projectId: string) =>
    request<ProjectApproval>(`/api/v1/requirements/projects/${encodeURIComponent(projectId)}/approve`, {
      method: 'POST',
    }),
  createProjectFromAnalysis: (payload: {
    name: string
    source_text: string
    client_id?: string
    analysis: ProjectAnalysis
  }) =>
    request<Project>('/api/v1/requirements/projects/from-analysis', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  matchEmployees: (required_skills: string[]) =>
    request<EmployeeMatch[]>('/api/v1/allocations/matches', {
      method: 'POST',
      body: JSON.stringify({ required_skills }),
    }),
  optimizeAllocations: (payload: {
    project_id: string
    required_skills: string[]
    total_hours: number
    start_date: string
    end_date: string
    max_team_size: number
  }) =>
    request<AllocationSuggestion[]>('/api/v1/allocations/optimize', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listProjectAllocations: (projectId: string) =>
    request<ProjectAllocation[]>(`/api/v1/allocations/projects/${encodeURIComponent(projectId)}`),
  approveProjectAllocations: (projectId: string) =>
    request<ProjectAllocation[]>(`/api/v1/allocations/projects/${encodeURIComponent(projectId)}/approve`, {
      method: 'POST',
    }),
  listTasks: () => request<Task[]>('/api/v1/tasks'),
  createTask: (payload: {
    project_id: string
    assignee_id?: string
    title: string
    description?: string
    priority: string
    estimated_hours: number
    due_date?: string
  }) => request<Task>('/api/v1/tasks', { method: 'POST', body: JSON.stringify(payload) }),
  generateTasks: (projectId: string) =>
    request<Task[]>(`/api/v1/tasks/generate/${encodeURIComponent(projectId)}`, { method: 'POST' }),
  updateTaskStatus: (taskId: string, status: string) =>
    request<Task>(`/api/v1/tasks/${encodeURIComponent(taskId)}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  listWorkLogs: () => request<WorkLog[]>('/api/v1/worklogs'),
  createWorkLog: (payload: {
    task_id: string
    employee_id: string
    work_date: string
    hours: number
    summary: string
    blocker?: string
  }) => request<WorkLog>('/api/v1/worklogs', { method: 'POST', body: JSON.stringify(payload) }),
  myEmployeeProfile: () => request<EmployeeProfile>('/api/v1/employee/me'),
  listMyTasks: () => request<Task[]>('/api/v1/employee/me/tasks'),
  updateMyTaskStatus: (taskId: string, status: string) =>
    request<Task>(`/api/v1/employee/me/tasks/${encodeURIComponent(taskId)}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  listMyWorkLogs: () => request<WorkLog[]>('/api/v1/employee/me/worklogs'),
  createMyWorkLog: (taskId: string, payload: {
    work_date: string
    hours: number
    summary: string
    blocker?: string
  }) =>
    request<WorkLog>(`/api/v1/employee/me/tasks/${encodeURIComponent(taskId)}/worklogs`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listEmployees: () => request<Employee[]>('/api/v1/employees'),
  createEmployee: (payload: {
    employee_code: string
    full_name: string
    email: string
    department_id?: string
    years_experience: number
    weekly_capacity_hours: number
  }) => request<Employee>('/api/v1/employees', { method: 'POST', body: JSON.stringify(payload) }),
  createEmployeeInvite: (employeeId: string) =>
    request<EmployeeInvite>(`/api/v1/employees/${encodeURIComponent(employeeId)}/invite`, { method: 'POST' }),
  listEmployeeSkills: (employeeId: string) =>
    request<EmployeeSkill[]>(`/api/v1/employees/${encodeURIComponent(employeeId)}/skills`),
  assignEmployeeSkill: (
    employeeId: string,
    payload: { skill_id: string; proficiency: string; years_experience: number },
  ) =>
    request<EmployeeSkill>(`/api/v1/employees/${encodeURIComponent(employeeId)}/skills`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listClients: () => request<Client[]>('/api/v1/clients'),
  createClient: (payload: {
    name: string
    contact_person?: string
    email?: string
    phone?: string
    industry?: string
  }) => request<Client>('/api/v1/clients', { method: 'POST', body: JSON.stringify(payload) }),
}
