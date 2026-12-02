import { NavLink, Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../auth'
import { Logo, SampleBadge, Spinner } from '../components/ui'

const links = [['/owner', 'Overview', true], ['/owner/products', 'Products'], ['/owner/activity', 'Customer activity']]

export default function OwnerLayout() {
  const { user, store, loading, logout } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center"><Spinner className="h-8 w-8" /></div>
  if (!user) return <Navigate to="/owner/login" replace />
  const cls = ({ isActive }) => `whitespace-nowrap rounded-xl px-4 py-2.5 text-sm font-medium transition ${isActive ? 'bg-white/10 text-bone' : 'text-ash hover:text-bone'}`
  return (
    <div className="min-h-screen md:flex">
      <aside className="border-b border-white/10 bg-graphite/60 md:sticky md:top-0 md:h-screen md:w-64 md:shrink-0 md:border-b-0 md:border-r">
        <div className="flex items-center justify-between gap-3 px-5 py-4 md:block md:p-6">
          <Logo />
          <button onClick={logout} className="text-xs text-ash hover:text-bone md:hidden">Sign out</button>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:px-4 md:pb-0" aria-label="Dashboard">
          {links.map(([to, label, end]) => <NavLink key={to} to={to} end={end} className={cls}>{label}</NavLink>)}
        </nav>
        <div className="hidden px-6 pt-8 md:absolute md:bottom-0 md:block md:w-64 md:pb-6">
          <p className="truncate text-sm font-semibold">{store.name}</p>
          {store.is_sample && <div className="mt-1"><SampleBadge /></div>}
          <p className="mt-1 truncate text-xs text-ash">{user.email}</p>
          <button onClick={logout} className="btn btn-ghost btn-sm mt-4 w-full">Sign out</button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 px-5 py-8 md:px-10 md:py-10"><Outlet /></main>
    </div>
  )
}
