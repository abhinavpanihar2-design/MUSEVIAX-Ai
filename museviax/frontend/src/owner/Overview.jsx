import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { EmptyState, ErrorBanner, Spinner } from '../components/ui'

const Stat = ({ label, value, hint }) => (
  <div className="panel p-5"><p className="text-sm text-ash">{label}</p><p className="mt-2 font-display text-3xl font-bold">{value}</p>{hint && <p className="mt-1 text-xs text-ash">{hint}</p>}</div>
)

export default function Overview() {
  const { store } = useAuth()
  const [s, setS] = useState(null)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const load = () => { setError(''); api.stats().then(setS).catch((e) => setError(e.message)) }
  useEffect(load, [])
  const link = `${window.location.origin}/stylist?store=${store.slug}`
  const copy = async () => { try { await navigator.clipboard.writeText(link); setCopied(true); setTimeout(() => setCopied(false), 1800) } catch { window.prompt('Copy this link:', link) } }

  if (error) return <ErrorBanner onRetry={load}>{error}</ErrorBanner>
  if (!s) return <div className="flex justify-center py-32"><Spinner className="h-8 w-8" /></div>
  const max = Math.max(1, ...s.sessions_by_day.map((d) => d.sessions))
  return (
    <div className="mx-auto max-w-5xl">
      <h1 className="font-display text-3xl font-bold">Overview</h1>
      <p className="mt-1 text-sm text-ash">Live numbers for {store.name}.</p>

      <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Products" value={s.products_total} hint={`${s.products_in_stock} in stock · ${s.products_out_of_stock} sold out · ${s.products_hidden} hidden`} />
        <Stat label="Styling sessions" value={s.sessions_total} hint={`${s.sessions_last_7_days} in the last 7 days`} />
        <Stat label="Average style score" value={s.average_score ?? '–'} hint={s.average_score == null ? 'No sessions yet' : 'Across all sessions'} />
        <Stat label="Recommendation taps" value={s.recommendation_clicks} hint={s.click_rate_percent == null ? 'None shown yet' : `${s.click_rate_percent}% of ${s.recommendations_shown} shown`} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section className="panel p-6">
          <h2 className="font-display text-lg font-bold">Sessions, last 7 days</h2>
          <div className="mt-6 flex h-40 items-end gap-3" role="img" aria-label="Bar chart of styling sessions per day">
            {s.sessions_by_day.map((d) => (
              <div key={d.date} className="flex h-full flex-1 flex-col items-center gap-2">
                <span className="text-xs text-silver">{d.sessions}</span>
                <div className="flex w-full flex-1 items-end">
                  <div className="w-full rounded-t-lg bg-gradient-to-t from-ash to-bone" style={{ height: d.sessions ? `${Math.max(8, (d.sessions / max) * 100)}%` : '4px', opacity: d.sessions ? 1 : 0.25 }} />
                </div>
                <span className="text-[11px] text-ash">{new Date(d.date + 'T00:00').toLocaleDateString('en-IN', { weekday: 'short' })}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="panel p-6">
          <h2 className="font-display text-lg font-bold">Most tapped products</h2>
          {s.top_clicked_products.length ? (
            <ol className="mt-4 space-y-3 text-sm">{s.top_clicked_products.map((p) => <li key={p.id} className="flex justify-between gap-3"><span className="truncate">{p.name}</span><span className="text-silver">{p.clicks}</span></li>)}</ol>
          ) : <p className="mt-4 text-sm text-ash">No customer has tapped a recommendation yet.</p>}
        </section>
      </div>

      <section className="panel mt-6 p-6">
        <h2 className="font-display text-lg font-bold">Your customer link</h2>
        <p className="mt-1 text-sm text-ash">Put this link (or a QR code of it) in your store. It opens the stylist connected to your inventory.</p>
        <div className="mt-4 flex flex-col gap-3 sm:flex-row">
          <input readOnly value={link} className="field flex-1 font-mono text-xs" onFocus={(e) => e.target.select()} aria-label="Customer link" />
          <button className="btn btn-primary" onClick={copy}>{copied ? 'Copied' : 'Copy link'}</button>
        </div>
        <p className="mt-3 text-xs text-ash">On a real store device, replace "localhost" with your computer's network address (see README).</p>
      </section>
      {s.products_total === 0 && <div className="mt-6"><EmptyState title="Add your first product" action={<Link to="/owner/products" className="btn btn-primary">Go to products</Link>}>Customers only see recommendations from products you add here.</EmptyState></div>}
    </div>
  )
}
