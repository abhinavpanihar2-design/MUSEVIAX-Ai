import { useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Logo, Navbar } from '../components/ui'

function Mirror() {
  // Decorative only: an abstract fitting-room mirror with a scan line. It shows no analysis data.
  return (
    <div className="relative mx-auto aspect-[3/4] w-full max-w-sm" aria-hidden="true">
      <div className="absolute inset-0 rounded-t-[999px] rounded-b-[2rem] border border-white/25 p-2"
        style={{ background: 'linear-gradient(160deg,#2a2c31 0%,#101012 45%,#3a3d44 100%)' }}>
        <div className="relative h-full w-full overflow-hidden rounded-t-[999px] rounded-b-[1.5rem] bg-obsidian">
          <div className="absolute inset-0 opacity-70" style={{ background: 'radial-gradient(120% 70% at 30% 0%, #c7ccd433, transparent 60%), linear-gradient(115deg, transparent 40%, #ffffff10 50%, transparent 60%)' }} />
          <div className="absolute inset-x-0 h-px animate-scan bg-gradient-to-r from-transparent via-silver to-transparent shadow-[0_0_24px_4px_#c7ccd466]" />
          <svg className="absolute inset-0 m-auto h-3/5 text-white/10" viewBox="0 0 100 160" fill="none" stroke="currentColor" strokeWidth="1">
            <circle cx="50" cy="22" r="14" /><path d="M20 150V70c0-18 12-30 30-30s30 12 30 30v80M20 70l-12 40M80 70l12 40" strokeLinejoin="round" />
          </svg>
        </div>
      </div>
      {[['-left-3 -top-3', 'border-l border-t'], ['-right-3 -top-3', 'border-r border-t'], ['-bottom-3 -left-3', 'border-b border-l'], ['-bottom-3 -right-3', 'border-b border-r']].map(([pos, b]) => (
        <span key={pos} className={`absolute h-5 w-5 border-silver/60 ${pos} ${b}`} />
      ))}
    </div>
  )
}

const STEPS = [
  ['Capture your outfit', 'Take a photo with your phone camera or upload one. No app and no account.'],
  ['We read the look', 'Museviax extracts your real colours, checks how they coordinate and estimates your style.'],
  ['See exactly why', 'Your score out of 100 comes with every rule behind it, so nothing is a black box.'],
  ['Shop what fits', 'We only suggest pieces this store has in stock right now, with sizes and a reason for each.'],
]

export default function Landing() {
  const { hash } = useLocation()
  useEffect(() => { if (hash) document.querySelector(hash)?.scrollIntoView({ behavior: 'smooth' }) }, [hash])
  return (
    <div>
      <Navbar />
      <main>
        <section className="relative overflow-hidden">
          <div className="pointer-events-none absolute -top-40 left-1/2 h-[520px] w-[820px] -translate-x-1/2 rounded-full opacity-40 blur-3xl" style={{ background: 'radial-gradient(closest-side,#c7ccd430,transparent)' }} />
          <div className="relative mx-auto grid max-w-6xl items-center gap-14 px-5 pb-24 pt-14 md:grid-cols-[1.15fr_.85fr] md:pt-24">
            <div className="animate-rise">
              <h1 className="font-display text-5xl font-extrabold leading-[1.02] tracking-tight sm:text-6xl lg:text-7xl">
                Know if it works <span className="metal">before you buy.</span>
              </h1>
              <p className="mt-6 max-w-md text-lg leading-relaxed text-silver">
                Step into the fitting room with an AI stylist. Snap your outfit and get an honest style score, colour analysis and matching pieces from this store's shelves.
              </p>
              <div className="mt-9 flex flex-wrap items-center gap-3">
                <Link to="/stylist" className="btn btn-primary px-8 py-4 text-base">Discover your style</Link>
                <a href="#how" className="btn btn-ghost px-6 py-4 text-base">How it works</a>
              </div>
              <p className="mt-6 text-sm text-ash">Your photo is analysed and discarded unless you choose to let the store keep it.</p>
            </div>
            <div className="animate-rise [animation-delay:.15s]"><Mirror /></div>
          </div>
        </section>

        <section id="how" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-20">
          <h2 className="max-w-lg font-display text-3xl font-bold sm:text-4xl">From photo to wardrobe in four steps</h2>
          <ol className="mt-12 grid gap-px overflow-hidden rounded-3xl border border-white/10 bg-white/10 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(([t, d], i) => (
              <li key={t} className="bg-obsidian p-7">
                <span className="font-display text-3xl font-bold text-ash">{i + 1}</span>
                <h3 className="mt-6 font-display text-lg font-bold">{t}</h3>
                <p className="mt-2 text-sm leading-relaxed text-ash">{d}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="mx-auto max-w-6xl px-5 pb-24">
          <div className="grid gap-10 rounded-[2rem] border border-white/10 bg-graphite/70 p-8 md:grid-cols-2 md:p-14">
            <div>
              <h2 className="font-display text-3xl font-bold">Honest by design</h2>
              <p className="mt-4 max-w-md leading-relaxed text-silver">
                No random scores and no pretend results. If a photo can't be analysed, we tell you why. We never claim body measurements or perfect fit.
              </p>
            </div>
            <ul className="space-y-4 text-silver">
              {['Every point of your score is explained by a visible rule.', 'Recommendations come only from products this store has in stock.', 'Photos are not stored unless you tick the consent box.', 'Store owners manage their own inventory in a private dashboard.'].map((t) => (
                <li key={t} className="flex gap-3"><svg className="mt-1 h-4 w-4 shrink-0 text-bone" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2"><path d="m3 8 3.5 3.5L13 5" /></svg>{t}</li>
              ))}
            </ul>
          </div>
        </section>
      </main>
      <footer className="border-t border-white/10 py-10">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 text-sm text-ash">
          <Logo />
          <Link to="/owner/login" className="hover:text-bone">Store owner sign in</Link>
        </div>
      </footer>
    </div>
  )
}
