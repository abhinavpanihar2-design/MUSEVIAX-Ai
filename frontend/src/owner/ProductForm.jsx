import { useRef, useState } from 'react'
import { api, assetUrl } from '../api'
import { ErrorBanner } from '../components/ui'

const CATS = ['Tops', 'Bottoms', 'Dresses', 'Outerwear', 'Footwear', 'Accessories']
const PRESETS = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'FREE', '6', '7', '8', '9', '10']

export default function ProductForm({ product, onClose, onSaved }) {
  const editing = !!product
  const fileRef = useRef(null)
  const [f, setF] = useState({
    name: product?.name || '', description: product?.description || '', price_inr: product?.price_inr ?? '',
    category: product?.category || 'Tops', color_hex: product?.color_hex || '', is_available: product?.is_available ?? true,
  })
  const [sizes, setSizes] = useState(product?.sizes || [])
  const [custom, setCustom] = useState('')
  const [images, setImages] = useState(product?.images || [])
  const [queued, setQueued] = useState([]) // files chosen before the product exists
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  const addSize = (label) => {
    label = label.trim().toUpperCase()
    if (label && !sizes.some((s) => s.label === label)) setSizes([...sizes, { label, quantity: 0 }])
    setCustom('')
  }
  const setQty = (label, v) => setSizes(sizes.map((s) => (s.label === label ? { ...s, quantity: Math.max(0, parseInt(v || 0, 10) || 0) } : s)))

  const chooseFiles = async (e) => {
    const files = [...e.target.files]; e.target.value = ''
    if (!files.length) return
    setError('')
    if (!editing) return setQueued([...queued, ...files])
    for (const file of files) {
      try { const p = await api.uploadImage(product.id, file); setImages(p.images); if (p.color_hex && !f.color_hex) setF((x) => ({ ...x, color_hex: p.color_hex })) }
      catch (err) { setError(`${file.name}: ${err.message}`) }
    }
  }
  const removeImage = async (img) => { try { const p = await api.deleteImage(product.id, img.id); setImages(p.images) } catch (err) { setError(err.message) } }

  const submit = async (e) => {
    e.preventDefault(); setError('')
    if (!f.name.trim()) return setError('Enter a product name.')
    if (!(Number(f.price_inr) > 0)) return setError('Enter a price greater than 0.')
    setBusy(true)
    const body = { name: f.name, description: f.description, price_inr: Number(f.price_inr), category: f.category, color_hex: f.color_hex || null, is_available: f.is_available, sizes }
    try {
      const saved = editing ? await api.updateProduct(product.id, body) : await api.createProduct(body)
      const failed = []
      for (const file of queued) { try { await api.uploadImage(saved.id, file) } catch (err) { failed.push(`${file.name}: ${err.message}`) } }
      if (failed.length) { setError(`Product saved, but some photos failed: ${failed.join('; ')}. Edit the product to retry.`); setBusy(false); return }
      onSaved()
    } catch (err) { setError(err.message); setBusy(false) }
  }

  return (
    <div role="dialog" aria-modal="true" aria-label={editing ? 'Edit product' : 'Add product'} className="fixed inset-0 z-50 overflow-y-auto bg-black/75 p-4 md:p-10">
      <form onSubmit={submit} noValidate className="panel mx-auto w-full max-w-2xl p-6 md:p-8">
        <div className="flex items-start justify-between"><h2 className="font-display text-2xl font-bold">{editing ? 'Edit product' : 'Add product'}</h2><button type="button" onClick={onClose} className="text-ash hover:text-bone" aria-label="Close">✕</button></div>
        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          <div className="sm:col-span-2"><label className="label" htmlFor="pn">Product name</label><input id="pn" className="field" value={f.name} onChange={set('name')} maxLength={150} required /></div>
          <div><label className="label" htmlFor="pp">Price (INR)</label><input id="pp" className="field" type="number" min="1" step="1" value={f.price_inr} onChange={set('price_inr')} required /></div>
          <div><label className="label" htmlFor="pc">Category</label><select id="pc" className="field" value={f.category} onChange={set('category')}>{CATS.map((c) => <option key={c}>{c}</option>)}</select></div>
          <div className="sm:col-span-2"><label className="label" htmlFor="pd">Description</label><textarea id="pd" rows={2} className="field" value={f.description} onChange={set('description')} maxLength={1000} /></div>
          <div>
            <label className="label" htmlFor="col">Main colour</label>
            <div className="flex items-center gap-3"><input id="col" type="color" value={f.color_hex || '#808080'} onChange={(e) => setF({ ...f, color_hex: e.target.value })} className="h-11 w-14 cursor-pointer" />
              <span className="text-xs text-ash">{f.color_hex ? f.color_hex : 'Not set. It will be detected from your first photo.'}</span>
              {f.color_hex && <button type="button" className="text-xs text-silver underline" onClick={() => setF({ ...f, color_hex: '' })}>Clear</button>}</div>
          </div>
          <label className="flex items-center gap-3 self-end pb-3 text-sm text-silver"><input type="checkbox" className="h-4 w-4 accent-white" checked={f.is_available} onChange={set('is_available')} />Available to recommend</label>
        </div>

        <div className="mt-7">
          <p className="label">Sizes and stock</p>
          <div className="flex flex-wrap gap-2">{PRESETS.map((p) => <button type="button" key={p} disabled={sizes.some((s) => s.label === p)} onClick={() => addSize(p)} className="chip hover:border-bone disabled:opacity-30">{p}</button>)}
            <input className="field !w-24 !py-1 text-xs" placeholder="Custom" value={custom} maxLength={10} onChange={(e) => setCustom(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addSize(custom) } }} aria-label="Custom size" /></div>
          {sizes.length === 0 ? <p className="mt-3 text-xs text-ash">Add at least one size to make this product recommendable.</p> : (
            <ul className="mt-4 grid gap-3 sm:grid-cols-2">{sizes.map((s) => (
              <li key={s.label} className="flex items-center gap-3 rounded-xl border border-white/10 px-3 py-2"><span className="w-12 font-semibold">{s.label}</span>
                <input type="number" min="0" className="field !py-1.5" value={s.quantity} onChange={(e) => setQty(s.label, e.target.value)} aria-label={`Stock for size ${s.label}`} />
                <button type="button" onClick={() => setSizes(sizes.filter((x) => x.label !== s.label))} className="text-ash hover:text-red-300" aria-label={`Remove size ${s.label}`}>✕</button></li>))}</ul>)}
        </div>

        <div className="mt-7">
          <p className="label">Photos</p>
          <div className="flex flex-wrap gap-3">
            {images.map((i) => <div key={i.id} className="group relative h-24 w-20 overflow-hidden rounded-xl"><img src={assetUrl(i.url)} alt="" className="h-full w-full object-cover" /><button type="button" onClick={() => removeImage(i)} className="absolute inset-0 bg-black/70 text-xs opacity-0 transition group-hover:opacity-100 focus:opacity-100">Remove</button></div>)}
            {queued.map((file, idx) => <div key={idx} className="relative flex h-24 w-20 items-center justify-center rounded-xl border border-dashed border-white/25 p-1 text-center text-[10px] text-ash">{file.name.slice(0, 16)}<button type="button" onClick={() => setQueued(queued.filter((_, i) => i !== idx))} className="absolute -right-1 -top-1 rounded-full bg-obsidian px-1.5 text-xs">✕</button></div>)}
            <button type="button" onClick={() => fileRef.current?.click()} className="flex h-24 w-20 items-center justify-center rounded-xl border border-dashed border-white/25 text-2xl text-ash hover:border-bone hover:text-bone" aria-label="Add photos">+</button>
          </div>
          <input ref={fileRef} type="file" multiple accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={chooseFiles} aria-label="Upload product photos" />
          <p className="mt-2 text-xs text-ash">JPG, PNG or WebP, up to 8 MB each, 6 photos max.{!editing && queued.length ? ' Photos upload when you save.' : ''}</p>
        </div>

        <div className="mt-6"><ErrorBanner>{error}</ErrorBanner></div>
        <div className="mt-7 flex justify-end gap-3"><button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button><button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : editing ? 'Save changes' : 'Add product'}</button></div>
      </form>
    </div>
  )
}
