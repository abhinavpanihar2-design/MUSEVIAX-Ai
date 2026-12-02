import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api } from '../api'
import { EmptyState, Navbar, ProductCard, SampleBadge, ScoreRing, Spinner, Swatch } from '../components/ui'

export default function Results() {
  const { id } = useParams()
  const { state } = useLocation()
  const [data, setData] = useState(state?.result || null)
  const [error, setError] = useState('')
  const [clicked, setClicked] = useState({})

  useEffect(() => {
    if (!data) api.session(id).then(setData).catch((e) => setError(e.message))
  }, [id])

  const interest = async (rec) => {
    setClicked((c) => ({ ...c, [rec.recommendation_id]: true }))
    try { await api.click(data.session_id, rec.recommendation_id) } catch { /* the confirmation is local; tracking is best-effort */ }
  }

  if (error) return <Shell><div className="mx-auto max-w-lg"><EmptyState title="Result not found" action={<Link to="/stylist" className="btn btn-primary">Analyse an outfit</Link>}>{error}</EmptyState></div></Shell>
  if (!data) return <Shell><div className="flex justify-center py-32"><Spinner className="h-8 w-8" /></div></Shell>

  return (
    <Shell>
      <div className="grid gap-8 lg:grid-cols-[320px_1fr]">
        <aside className="panel flex flex-col items-center p-8 text-center lg:sticky lg:top-24 lg:self-start">
          <ScoreRing score={data.score} />
          <p className="mt-5 font-display text-2xl font-bold">{data.score_label}</p>
          <p className="mt-1 text-sm text-ash">Style: <span className="text-bone">{data.style.label}</span></p>
          <p className="mt-3 text-sm leading-relaxed text-silver">{data.style.description}</p>
          <p className="mt-3 text-xs text-ash">{data.style.basis}</p>
          <Link to="/stylist" className="btn btn-ghost btn-sm mt-6">Analyse another outfit</Link>
        </aside>

        <div className="space-y-6">
          {data.warnings.map((w) => <div key={w} className="rounded-2xl border border-amber-300/25 bg-amber-300/5 px-4 py-3 text-sm text-amber-100">{w}</div>)}

          <Card title="Colours detected">
            <div className="mb-4 flex h-3 overflow-hidden rounded-full">
              {data.colors.map((c) => <span key={c.hex} style={{ background: c.hex, width: `${c.percentage}%` }} title={`${c.name} ${c.percentage}%`} />)}
            </div>
            <div className="grid gap-4 sm:grid-cols-2">{data.colors.map((c) => <Swatch key={c.hex} hex={c.hex} name={c.name} pct={c.percentage} />)}</div>
          </Card>

          <Card title="Colour coordination">
            <p className="font-semibold">{data.coordination.label}</p>
            <p className="mt-1 text-sm text-silver">{data.coordination.explanation}</p>
            <p className="mt-3 text-xs text-ash">{data.coordination.main_colour_count} main colour{data.coordination.main_colour_count === 1 ? '' : 's'} · {data.coordination.neutral_percentage}% neutral</p>
          </Card>

          <Card title="Clothing categories">
            {data.categories_supported ? (
              <ul className="grid gap-3 sm:grid-cols-2">
                {data.categories.map((c) => (
                  <li key={c.category} className="flex items-center justify-between rounded-2xl bg-white/[0.04] px-4 py-3 text-sm">
                    <span className="font-semibold">{c.category}</span>
                    {c.color && <span className="flex items-center gap-2 text-silver"><i className="h-3 w-3 rounded-full border border-white/30" style={{ background: c.color.hex }} />{c.color.name}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-silver">Not detected. No clothing-detection model is active on this server, so Museviax won't guess your garments. The colour analysis above is still real. <span className="text-ash">(Store owners: see docs/AI_ENGINE.md.)</span></p>
            )}
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card title="Styling strengths">
              {data.strengths.length ? <List items={data.strengths} /> : <p className="text-sm text-ash">The styling rules found no standout strengths in this outfit.</p>}
            </Card>
            <Card title="Suggestions to improve">
              <List items={data.suggestions} />
            </Card>
          </div>

          <Card title="How your score was calculated">
            <ul className="space-y-4">
              {data.score_breakdown.map((b) => (
                <li key={b.key}>
                  <div className="flex items-baseline justify-between text-sm"><span className="font-semibold">{b.label}</span><span className="text-silver">{b.points == null ? 'Not assessed' : `${b.points} / ${b.max_points}`}</span></div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/10"><div className="h-full rounded-full bg-gradient-to-r from-bone to-ash" style={{ width: b.points == null ? 0 : `${(b.points / b.max_points) * 100}%` }} /></div>
                  <p className="mt-1.5 text-xs text-ash">{b.explanation}</p>
                </li>
              ))}
            </ul>
            <p className="mt-5 text-xs text-ash">Analysed by: {data.detector.name}. Scores come from fixed, visible rules, never random numbers.</p>
          </Card>
        </div>
      </div>

      <section className="mt-16">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="font-display text-3xl font-bold">Recommended in {data.store.name}</h2>
            <p className="mt-1 text-sm text-ash">Only items currently in stock in this store.</p>
          </div>
          {data.store.is_sample && <span className="flex items-center gap-2 text-xs text-ash"><SampleBadge /> Sample development data</span>}
        </div>
        {data.recommendations.length ? (
          <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {data.recommendations.map((r) => <ProductCard key={r.recommendation_id} rec={r} onInterest={interest} interested={!!clicked[r.recommendation_id]} />)}
          </div>
        ) : (
          <div className="mt-8"><EmptyState title="No matching products right now">This store has no in-stock pieces that suit this outfit. Ask a store associate for help, or try another outfit.</EmptyState></div>
        )}
      </section>
    </Shell>
  )
}

const Shell = ({ children }) => (<div><Navbar /><main className="mx-auto max-w-6xl px-5 py-10 md:py-14">{children}</main></div>)
const Card = ({ title, children }) => (<section className="panel p-6 md:p-7"><h2 className="mb-4 font-display text-lg font-bold">{title}</h2>{children}</section>)
const List = ({ items }) => (<ul className="space-y-3 text-sm text-silver">{items.map((t) => <li key={t} className="flex gap-3"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-bone" />{t}</li>)}</ul>)
