import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { ErrorBanner, Logo, Spinner } from '../components/ui'

export default function AuthPage({ mode }) {
  const isRegister = mode === 'register'
  const { user, loading, login, register } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ full_name: '', store_name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (!loading && user) return <Navigate to="/owner" replace />

  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try {
      if (isRegister) await register(f); else await login(f.email, f.password)
      nav('/owner')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <div className="grid min-h-screen md:grid-cols-2">
      <div className="relative hidden flex-col justify-between overflow-hidden border-r border-white/10 p-12 md:flex" style={{ background: 'radial-gradient(90% 60% at 20% 0%, #2a2c31, #08080a 70%)' }}>
        <Logo />
        <div>
          <h2 className="max-w-sm font-display text-4xl font-extrabold leading-tight">Your inventory. Their perfect outfit.</h2>
          <p className="mt-4 max-w-sm text-silver">Manage stock, see what customers are styling, and which recommendations they actually tap.</p>
        </div>
        <p className="text-xs text-ash">Each store sees only its own inventory and activity.</p>
      </div>
      <div className="flex items-center justify-center px-6 py-14">
        <form onSubmit={submit} className="w-full max-w-sm" noValidate>
          <div className="mb-10 md:hidden"><Logo /></div>
          <h1 className="font-display text-3xl font-bold">{isRegister ? 'Create your store account' : 'Welcome back'}</h1>
          <p className="mt-2 text-sm text-ash">{isRegister ? 'Register your store to manage products and see customer styling activity.' : 'Sign in to manage your store.'}</p>
          <div className="mt-8 space-y-4">
            {isRegister && (<>
              <div><label className="label" htmlFor="fn">Your name</label><input id="fn" className="field" value={f.full_name} onChange={set('full_name')} autoComplete="name" required /></div>
              <div><label className="label" htmlFor="sn">Store name</label><input id="sn" className="field" value={f.store_name} onChange={set('store_name')} placeholder="e.g. Westside Jabalpur" required /></div>
            </>)}
            <div><label className="label" htmlFor="em">Email</label><input id="em" type="email" className="field" value={f.email} onChange={set('email')} autoComplete="email" required /></div>
            <div><label className="label" htmlFor="pw">Password</label><input id="pw" type="password" className="field" value={f.password} onChange={set('password')} autoComplete={isRegister ? 'new-password' : 'current-password'} required />
              {isRegister && <p className="mt-1.5 text-xs text-ash">At least 8 characters, with a letter and a number.</p>}</div>
          </div>
          <div className="mt-5"><ErrorBanner>{error}</ErrorBanner></div>
          <button className="btn btn-primary mt-6 w-full py-3.5" disabled={busy}>{busy ? <Spinner className="h-4 w-4" /> : isRegister ? 'Create account' : 'Sign in'}</button>
          <p className="mt-6 text-center text-sm text-ash">
            {isRegister ? <>Already registered? <Link className="text-bone underline underline-offset-4" to="/owner/login">Sign in</Link></> : <>New store? <Link className="text-bone underline underline-offset-4" to="/owner/register">Create an account</Link></>}
          </p>
          {!isRegister && <p className="mt-6 rounded-2xl border border-white/10 p-4 text-xs leading-relaxed text-ash">Trying the sample data? Sign in with <span className="text-silver">demo@example.com</span> / <span className="text-silver">DemoPass123</span> (only exists if you ran the sample-data setup).</p>}
        </form>
      </div>
    </div>
  )
}
