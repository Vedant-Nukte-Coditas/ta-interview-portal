import { NavLink, Outlet } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { useLogout, useMe } from '@/features/accounts/api'
import { navItems } from './nav'

export function AppShell() {
  const { data: me } = useMe()
  const logout = useLogout()
  if (!me) return null

  return (
    <div className="min-h-screen">
      <header className="flex items-center gap-6 border-b px-6 py-3">
        <span className="font-semibold">TA Interview Portal</span>
        <nav className="flex gap-4 text-sm">
          {navItems
            .filter((item) => item.roles.includes(me.role))
            .map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  isActive ? 'font-medium underline' : 'text-neutral-600'
                }
              >
                {item.label}
              </NavLink>
            ))}
        </nav>
        <span className="ml-auto text-sm text-neutral-600">{me.name}</span>
        <Button variant="outline" size="sm" onClick={() => logout.mutate()}>
          Log out
        </Button>
      </header>
      <main className="p-6">
        <Outlet />
      </main>
    </div>
  )
}
