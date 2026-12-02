import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import CameraModal from '../components/CameraModal'
import { EmptyState, ErrorBanner, Navbar, SampleBadge } from '../components/ui'

const MAX_MB = 8

export default function Stylist() {
  const nav = useNavigate()
  const [params] = useSearchParams()
  const fileInput = useRef(null)
  const [stores, setStores] = useState(null)
  const [storeSlug, setStoreSlug] = useState(params.get('store') || localStorage.getItem('museviax_store') || '')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [camera, setCamera] = useState(false)
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)

  const loadStores = () => { setError(''); api.stores().then((d) => setStores(d.stores)).catch((e) => setError(e.message)) }
  useEffect(loadStores, [])
  useEffect(() => {
    if (stores && !stores.some((s) => s.slug === storeSlug)) setStoreSlug(stores.length === 1 ? stores[0].slug : '')
  }, [stores])
  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview])

  const pick = (f) => {
    setError('')
    if (!f) return
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) return setError('Please choose a JPG, PNG or WebP photo.')
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That photo is larger than ${MAX_MB} MB. Please choose a smaller one.`)
    setFile(f); setPreview(URL.createObjectURL(f)); setCamera(false)
  }
  const clear = () => { setFile(null); setPreview(null); setError(''); if (fileInput.current) fileInput.current.value = '' }

  const analyse = async () => {
    setBusy(true); setError('')
    try {
      localStorage.setItem('museviax_store', storeSlug)
      const result = await api.analyze(file, storeSlug, consent)
      nav(`/results/${result.session_id}`, { state: { result } })
    } catch (e) { setError(e.message); setBusy(false) }
  }

  const noStores = stores && stores.length === 0
  return (
    <div>
      <Navbar />
      <main className="mx-auto max-w-5xl px-5 py-10 md:py-16">
        <h1 className="font-display text-4xl font-extrabold sm:text-5xl">Your AI stylist</h1>
        <p className="mt-3 max-w-xl text-silver">Photograph your whole outfit in good light, standing against a plain background if you can.</p>

        <div className="mt-10 grid gap-8 md:grid-cols-[1.1fr_.9fr]">
          <section>
            {preview ? (
              <div className="relative overflow-hidden rounded-3xl border border-white/15 bg-graphite">
                <img src={preview} alt="Your outfit preview" className="mx-auto max-h-[70vh] w-full object-contain" />
                {busy && (
                  <div className="absolute inset-0 bg-obsidian/60 backdrop-blur-[2px]" role="status" aria-live="polite">
                    <div className="absolute inset-x-0 h-px animate-scan bg-gradient-to-r from-transparent via-bone to-transparent shadow-[0_0_28px_6px_#f4f4f288]" />
                    <p className="absolute inset-x-0 bottom-6 text-center font-display text-lg font-bold">Analysing your outfit…</p>
                  </div>
                )}
              </div>
            ) : (
              <div
                onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
                onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]) }}
                className={`flex min-h-[22rem] flex-col items-center justify-center rounded-3xl border border-dashed px-6 py-12 text-center transition ${drag ? 'border-bone bg-white/5' : 'border-white/20 bg-graphite/50'}`}>
                <svg width="40" height="40" viewBox="0 0 40 40" fill="none" stroke="#c7ccd4" strokeWidth="1.5" aria-hidden="true"><rect x="5" y="9" width="30" height="24" rx="4" /><circle cx="20" cy="21" r="6" /><path d="M14 9l2-4h8l2 4" /></svg>
                <p className="mt-4 font-display text-xl font-bold">Add a photo of your outfit</p>
                <p className="mt-1 text-sm text-ash">Drag a photo here, or choose how to add one. JPG, PNG or WebP up to {MAX_MB} MB.</p>
                <div className="mt-7 flex flex-wrap justify-center gap-3">
                  <button className="btn btn-primary" onClick={() => setCamera(true)}>Use camera</button>
                  <button className="btn btn-ghost" onClick={() => fileInput.current?.click()}>Upload a photo</button>
                </div>
              </div>
            )}
            <input ref={fileInput} type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" aria-label="Upload outfit photo" onChange={(e) => pick(e.target.files[0])} />
            {preview && !busy && (
              <div className="mt-4 flex flex-wrap gap-3">
                <button className="btn btn-ghost btn-sm" onClick={() => fileInput.current?.click()}>Replace photo</button>
                <button className="btn btn-ghost btn-sm" onClick={() => setCamera(true)}>Retake with camera</button>
                <button className="btn btn-danger btn-sm" onClick={clear}>Remove</button>
              </div>
            )}
          </section>

          <section className="space-y-5">
            {noStores ? (
              <EmptyState title="No stores are connected yet">A store owner needs to register and add products before the stylist can recommend anything.</EmptyState>
            ) : (
              <div className="panel p-6">
                <label htmlFor="store" className="label">Shopping at</label>
                <select id="store" className="field" value={storeSlug} onChange={(e) => setStoreSlug(e.target.value)} disabled={!stores || busy}>
                  <option value="">{stores ? 'Choose a store…' : 'Loading stores…'}</option>
                  {stores?.map((s) => <option key={s.slug} value={s.slug}>{s.name}{s.available_products ? '' : ' (no products yet)'}</option>)}
                </select>
                {stores?.find((s) => s.slug === storeSlug)?.is_sample && <p className="mt-3 flex items-center gap-2 text-xs text-ash"><SampleBadge /> This store contains sample development data, not real inventory.</p>}

                <label className="mt-6 flex cursor-pointer items-start gap-3 text-sm text-silver">
                  <input type="checkbox" className="mt-1 h-4 w-4 accent-white" checked={consent} onChange={(e) => setConsent(e.target.checked)} disabled={busy} />
                  <span>Let this store keep my photo to improve its styling service. <span className="text-ash">Optional. If unticked, your photo is deleted right after analysis.</span></span>
                </label>

                <button className="btn btn-primary mt-6 w-full py-4 text-base" disabled={!file || !storeSlug || busy} onClick={analyse}>
                  {busy ? 'Analysing…' : 'Analyse outfit'}
                </button>
                {!busy && (!file || !storeSlug) && <p className="mt-3 text-center text-xs text-ash">{!file ? 'Add a photo' : 'Choose a store'} to continue.</p>}
              </div>
            )}
            <ErrorBanner onRetry={!stores ? loadStores : undefined}>{error}</ErrorBanner>
            <p className="px-1 text-xs leading-relaxed text-ash">Museviax estimates style from colour and, where a clothing model is installed, garment types. It does not measure your body or predict fit.</p>
          </section>
        </div>
      </main>
      {camera && <CameraModal onCapture={pick} onClose={() => setCamera(false)} />}
    </div>
  )
}
