import { useEffect, useState } from 'react'
import { api } from '../api'
import { EmptyState, ErrorBanner, Spinner } from '../components/ui'

export default function Activity() {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  const load = () => { setError(''); api.activity().then((d) => setRows(d.sessions)).catch((e) => setError(e.message)) }
  useEffect(load, [])
  const openPhoto = async (id) => { try { window.open(await api.sessionImage(id), '_blank') } catch (e) { setError(e.message) } }

  return (
    <div className="mx-auto max-w-6xl">
      <h1 className="font-display text-3xl font-bold">Customer activity</h1>
      <p className="mt-1 text-sm text-ash">Recent styling sessions at your store and the recommendations customers tapped. Photos appear only when the customer consented.</p>
      <div className="mt-6"><ErrorBanner onRetry={load}>{error}</ErrorBanner></div>
      {!rows && !error && <div className="flex justify-center py-24"><Spinner className="h-8 w-8" /></div>}
      {rows && rows.length === 0 && <div className="mt-6"><EmptyState title="No styling sessions yet">When customers use your store link, their sessions will appear here.</EmptyState></div>}
      {rows && rows.length > 0 && (
        <div className="panel mt-6 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-xs text-ash"><tr><th className="p-4 font-medium">When</th><th className="p-4 font-medium">Score</th><th className="p-4 font-medium">Style</th><th className="p-4 font-medium">Colours</th><th className="p-4 font-medium">Recommended</th><th className="p-4 font-medium">Tapped</th><th className="p-4" /></tr></thead>
            <tbody>{rows.map((r) => (
              <tr key={r.id} className="border-t border-white/10 align-top">
                <td className="whitespace-nowrap p-4 text-silver">{new Date(r.created_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</td>
                <td className="p-4 font-semibold">{r.score}</td><td className="p-4">{r.style}</td><td className="p-4 text-silver">{r.colors.join(', ')}</td>
                <td className="p-4">{r.recommended}</td><td className="p-4 text-silver">{r.clicked.length ? r.clicked.join(', ') : '–'}</td>
                <td className="p-4">{r.image_saved && <button className="btn btn-ghost btn-sm" onClick={() => openPhoto(r.id)}>View photo</button>}</td>
              </tr>))}</tbody>
          </table>
        </div>
      )}
    </div>
  )
}
