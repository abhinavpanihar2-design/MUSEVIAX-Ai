import { Link } from 'react-router-dom'
import { assetUrl, inr } from '../api'

export function Logo({ className = '' }) {
  return (
    <Link to="/" className={`inline-flex items-center gap-2.5 ${className}`} aria-label="Museviax home">
      <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="9" fill="#f4f4f2" />
        <path d="M7 24V8l9 11 9-11v16" fill="none" stroke="#08080a" strokeWidth="2.6" strokeLinejoin="round" />
      </svg>
      <span className="font-display text-lg font-extrabold tracking-[0.18em]">MUSEVIAX</span>
    </Link>
  )
}

export function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-white/5 bg-obsidian/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
        <Logo />
        <nav className="flex items-center gap-2 text-sm">
          <Link to="/#how" className="hidden px-3 py-2 text-silver hover:text-bone sm:block">How it works</Link>
          <Link to="/owner/login" className="px-3 py-2 text-silver hover:text-bone">Store owners</Link>
          <Link to="/stylist" className="btn btn-primary btn-sm">Discover your style</Link>
        </nav>
      </div>
    </header>
  )
}

export function Spinner({ className = 'h-5 w-5' }) {
  return <span role="status" aria-label="Loading" className={`inline-block animate-spin rounded-full border-2 border-white/20 border-t-bone ${className}`} />
}

export function ErrorBanner({ children, onRetry }) {
  if (!children) return null
  return (
    <div role="alert" className="flex items-start justify-between gap-4 rounded-2xl border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">
      <span>{children}</span>
      {onRetry && <button onClick={onRetry} className="shrink-0 font-semibold underline underline-offset-4">Try again</button>}
    </div>
  )
}

export function EmptyState({ title, children, action }) {
  return (
    <div className="flex flex-col items-center rounded-3xl border border-dashed border-white/15 px-6 py-14 text-center">
      <svg width="44" height="44" viewBox="0 0 44 44" fill="none" stroke="#8b909a" strokeWidth="1.5" aria-hidden="true">
        <path d="M14 8 8 14l6 4v18h16V18l6-4-6-6c-1 3-4 5-8 5s-7-2-8-5Z" strokeLinejoin="round" />
      </svg>
      <h3 className="mt-4 font-display text-xl font-bold">{title}</h3>
      <p className="mt-2 max-w-sm text-sm text-ash">{children}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  )
}

export function SampleBadge() {
  return <span className="rounded-full bg-amber-300/90 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-black">Sample</span>
}

export function ScoreRing({ score, size = 168 }) {
  const r = 70, c = 2 * Math.PI * r
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg viewBox="0 0 160 160" className="-rotate-90" width={size} height={size} role="img" aria-label={`Style score ${score} out of 100`}>
        <defs>
          <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#f4f4f2" /><stop offset="1" stopColor="#8b909a" /></linearGradient>
        </defs>
        <circle cx="80" cy="80" r={r} fill="none" stroke="#ffffff14" strokeWidth="8" />
        <circle cx="80" cy="80" r={r} fill="none" stroke="url(#ring)" strokeWidth="8" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - score / 100)} style={{ transition: 'stroke-dashoffset 1.2s cubic-bezier(.2,.7,.2,1)' }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-5xl font-extrabold leading-none">{score}</span>
        <span className="mt-1 text-xs text-ash">out of 100</span>
      </div>
    </div>
  )
}

export function Swatch({ hex, name, pct, size = 'h-10 w-10' }) {
  return (
    <div className="flex items-center gap-3">
      <span className={`${size} shrink-0 rounded-xl border border-white/20`} style={{ background: hex }} />
      <div className="text-sm leading-tight">
        <div className="font-semibold">{name}</div>
        <div className="text-xs text-ash">{hex}{pct != null ? ` · ${pct}%` : ''}</div>
      </div>
    </div>
  )
}

export function ProductCard({ rec, onInterest, interested }) {
  const p = rec.product
  const img = p.images[0]
  return (
    <article className="flex flex-col overflow-hidden rounded-3xl border border-white/10 bg-graphite/80">
      <div className="relative aspect-[3/4] bg-steel">
        {img ? <img src={assetUrl(img)} alt={p.name} loading="lazy" className="h-full w-full object-cover" />
          : <div className="flex h-full items-center justify-center font-display text-5xl text-ash">{p.category[0]}</div>}
        <div className="absolute left-3 top-3 flex gap-2">
          {p.is_sample && <SampleBadge />}
        </div>
        <div className="absolute right-3 top-3 rounded-full bg-obsidian/80 px-2.5 py-1 text-xs font-semibold backdrop-blur">{rec.match_score}% match</div>
      </div>
      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-start justify-between gap-3">
          <h3 className="font-display text-lg font-bold leading-snug">{p.name}</h3>
          <span className="shrink-0 font-semibold">{inr(p.price_inr)}</span>
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <span className="chip">{p.category}</span>
          {p.color_hex && <span className="chip gap-1.5"><i className="inline-block h-2.5 w-2.5 rounded-full border border-white/30" style={{ background: p.color_hex }} />{p.color_name}</span>}
          <span className={`chip ${p.stock_status === 'low_stock' ? 'border-amber-300/50 text-amber-200' : 'border-emerald-300/40 text-emerald-200'}`}>
            {p.stock_status === 'low_stock' ? 'Low stock' : 'In stock'}
          </span>
        </div>
        <p className="mt-3 text-sm text-ash">Sizes: <span className="text-silver">{p.sizes_available.join(', ')}</span></p>
        <p className="mt-3 flex-1 rounded-2xl bg-white/[0.04] p-3 text-sm leading-relaxed text-silver"><span className="font-semibold text-bone">Why it matches: </span>{rec.reason}</p>
        <button onClick={() => onInterest(rec)} disabled={interested} className={`btn btn-sm mt-4 ${interested ? 'btn-ghost' : 'btn-primary'}`}>
          {interested ? 'Saved. Show this to a store associate' : "I'm interested in this"}
        </button>
      </div>
    </article>
  )
}
