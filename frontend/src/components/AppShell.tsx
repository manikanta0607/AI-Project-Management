import { Activity, BriefcaseBusiness, FolderKanban, LayoutDashboard, ListTodo, Moon, Shield, Sun, UserRound, UsersRound } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

const navItems = [
  { to: '/super-admin', label: 'Super Admin', icon: Shield },
  { to: '/manager', label: 'Manager', icon: BriefcaseBusiness },
  { to: '/projects', label: 'Projects', icon: FolderKanban },
  { to: '/tasks', label: 'Tasks', icon: ListTodo },
  { to: '/allocations', label: 'Team allocation', icon: UsersRound },
  { to: '/employee', label: 'Employee', icon: UserRound },
]

export function AppShell() {
  const { user, logout } = useAuth()
  const [dark, setDark] = useState(true)

  return (
    <div className={dark ? 'dark' : ''}>
      <div className="flex min-h-screen bg-slate-100 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
        <aside className="hidden w-64 border-r border-slate-200 bg-white p-5 md:flex md:flex-col dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-3 px-2">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-cyan-500 text-slate-950">
              <Activity size={22} />
            </div>
            <div>
              <p className="font-semibold">TaskPilot AI</p>
              <p className="text-xs text-slate-500">Enterprise</p>
            </div>
          </div>
          <nav className="mt-8 space-y-1">
            {navItems
              .filter(({ to }) => to !== '/super-admin' || user?.is_super_admin)
              .map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm ${
                    isActive
                      ? 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-300'
                      : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
                  }`
                }
              >
                <Icon size={18} />
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-auto border-t border-slate-200 pt-4 dark:border-slate-800">
            <p className="truncate px-2 text-sm font-medium">{user?.full_name}</p>
            <p className="truncate px-2 text-xs text-slate-500">{user?.email}</p>
            <button
              type="button"
              onClick={logout}
              className="mt-4 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Sign out
            </button>
          </div>
        </aside>
        <div className="min-w-0 flex-1">
          <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-5 md:px-8 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <LayoutDashboard size={16} />
              Workspace
            </div>
            <button
              type="button"
              aria-label="Toggle theme"
              onClick={() => setDark((value) => !value)}
              className="grid h-9 w-9 place-items-center rounded-lg border border-slate-200 dark:border-slate-700"
            >
              {dark ? <Moon size={16} /> : <Sun size={16} />}
            </button>
          </header>
          <main className="p-5 md:p-8">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  )
}
