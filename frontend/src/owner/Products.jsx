import { useEffect, useState } from 'react'
import { api, assetUrl, inr } from '../api'
import { EmptyState, ErrorBanner, SampleBadge, Spinner } from '../components/ui'
import ProductForm from './ProductForm'

const CATS = ['Tops', 'Bottoms', 'Dresses', 'Outerwear', 'Footwear', 'Accessories']

function status(p) {
  if (!p.is_available) return ['Hidden', 'text-ash']
  if (p.total_stock === 0) return ['Sold out', 'text-red-300']
  if (p.total_stock <= 5) return ['Low stock', 'text-amber-200']
  return ['In stock', 'text-emerald-200']
}

export default function Products() {
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('')
  const [st, setSt] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState(null) // null | 'new' | product
  const [deleting, setDeleting] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => {
    setError('')
    api.products({ q, category, status: st }).then(setData).catch((e) => setError(e.message))
  }
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t) }, [q, category, st])

  const toggle = async (p) => {
    try { await api.updateProduct(p.id, { name: p.name, description: p.description, price_inr: p.price_inr, category: p.category, color_hex: p.color_hex, is_available: !p.is_available, sizes: p.sizes }); load() }
    catch (e) { setError(e.message) }
  }
  const confirmDelete = async () => {
    setBusy(true)
    try { await api.deleteProduct(deleting.id); setDeleting(null); load() } catch (e) { setError(e.message); setDeleting(null) } finally { setBusy(false) }
  }
  const filtered = q || category || st

  return (
    <div className="mx-auto max-w-6xl">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div><h1 className="font-display text-3xl font-bold">Products</h1><p className="mt-1 text-sm text-ash">Your inventory. Only available, in-stock items are ever recommended to customers.</p></div>
        <button className="btn btn-primary" onClick={() => setEditing('new')}>Add product</button>
      </div>

      <div className="mt-6 grid gap-3 sm:grid-cols-[1fr_auto_auto]">
        <input className="field" type="search" placeholder="Search products by name" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search products" />
        <select className="field" value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Filter by category"><option value="">All categories</option>{CATS.map((c) => <option key={c}>{c}</option>)}</select>
        <select className="field" value={st} onChange={(e) => setSt(e.target.value)} aria-label="Filter by status"><option value="">All statuses</option><option value="in_stock">In stock</option><option value="out_of_stock">Sold out</option><option value="hidden">Hidden</option></select>
      </div>

      <div className="mt-5"><ErrorBanner onRetry={load}>{error}</ErrorBanner></div>
      {!data && !error && <div className="flex justify-center py-24"><Spinner className="h-8 w-8" /></div>}
      {data && data.products.length === 0 && (
        <div className="mt-6">{filtered
          ? <EmptyState title="No products match your filters" action={<button className="btn btn-ghost" onClick={() => { setQ(''); setCategory(''); setSt('') }}>Clear filters</button>}>Try a different search or clear the filters.</EmptyState>
          : <EmptyState title="No products yet" action={<button className="btn btn-primary" onClick={() => setEditing('new')}>Add your first product</button>}>Add the clothes you stock, with photos, sizes and stock, so Museviax can recommend them.</EmptyState>}</div>
      )}
      {data && data.products.length > 0 && (
        <ul className="mt-6 grid gap-3">
          {data.products.map((p) => {
            const [label, tone] = status(p)
            return (
              <li key={p.id} className="panel flex flex-wrap items-center gap-4 p-4">
                <div className="h-20 w-16 shrink-0 overflow-hidden rounded-xl bg-steel">{p.images[0] ? <img src={assetUrl(p.images[0].url)} alt="" className="h-full w-full object-cover" /> : <div className="flex h-full items-center justify-center text-ash">{p.category[0]}</div>}</div>
                <div className="min-w-[10rem] flex-1">
                  <p className="flex flex-wrap items-center gap-2 font-semibold">{p.name} {p.is_sample && <SampleBadge />}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ash">
                    <span>{p.category}</span>
                    {p.color_hex && <span className="flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-full border border-white/30" style={{ background: p.color_hex }} />{p.color_name}</span>}
                    <span>Sizes: {p.sizes.length ? p.sizes.map((s) => `${s.label}(${s.quantity})`).join(' ') : 'none'}</span>
                  </p>
                </div>
                <div className="text-right"><p className="font-semibold">{inr(p.price_inr)}</p><p className={`text-xs ${tone}`}>{label} · {p.total_stock} units</p></div>
                <div className="flex gap-2">
                  <button className="btn btn-ghost btn-sm" onClick={() => toggle(p)}>{p.is_available ? 'Hide' : 'Show'}</button>
                  <button className="btn btn-ghost btn-sm" onClick={() => setEditing(p)}>Edit</button>
                  <button className="btn btn-danger btn-sm" onClick={() => setDeleting(p)}>Delete</button>
                </div>
              </li>
            )
          })}
        </ul>
      )}

      {editing && <ProductForm product={editing === 'new' ? null : editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load() }} />}
      {deleting && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-5">
          <div className="panel w-full max-w-sm p-7">
            <h2 className="font-display text-xl font-bold">Delete this product?</h2>
            <p className="mt-2 text-sm text-ash">"{deleting.name}" and its photos will be permanently removed. This cannot be undone.</p>
            <div className="mt-6 flex justify-end gap-3"><button className="btn btn-ghost btn-sm" onClick={() => setDeleting(null)}>Keep product</button><button className="btn btn-danger btn-sm" disabled={busy} onClick={confirmDelete}>{busy ? 'Deleting…' : 'Delete product'}</button></div>
          </div>
        </div>
      )}
    </div>
  )
}
