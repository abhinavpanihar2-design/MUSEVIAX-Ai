import { useEffect, useRef, useState } from 'react'

export default function CameraModal({ onCapture, onClose }) {
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const [facing, setFacing] = useState('environment')
  const [error, setError] = useState('')
  const [ready, setReady] = useState(false)

  useEffect(() => {
    let cancelled = false
    setReady(false)
    setError('')
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('This browser cannot open the camera here (it needs https or localhost). Use "Upload a photo" instead.')
      return
    }
    navigator.mediaDevices.getUserMedia({ video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 1280 } }, audio: false })
      .then((s) => {
        if (cancelled) return s.getTracks().forEach((t) => t.stop())
        streamRef.current = s
        videoRef.current.srcObject = s
        videoRef.current.play().then(() => setReady(true)).catch(() => {})
      })
      .catch((e) => setError(e.name === 'NotAllowedError' ? 'Camera permission was denied. Allow camera access in your browser settings, or upload a photo instead.' : 'No camera could be opened on this device. Upload a photo instead.'))
    return () => { cancelled = true; streamRef.current?.getTracks().forEach((t) => t.stop()) }
  }, [facing])

  const snap = () => {
    const v = videoRef.current
    const c = document.createElement('canvas')
    c.width = v.videoWidth; c.height = v.videoHeight
    c.getContext('2d').drawImage(v, 0, 0)
    c.toBlob((b) => b && onCapture(new File([b], 'camera-outfit.jpg', { type: 'image/jpeg' })), 'image/jpeg', 0.92)
  }

  return (
    <div role="dialog" aria-modal="true" aria-label="Camera" className="fixed inset-0 z-50 flex flex-col bg-black/95">
      <div className="relative flex-1 overflow-hidden">
        <video ref={videoRef} playsInline muted className="h-full w-full object-contain" />
        {error && <p className="absolute inset-0 m-auto h-fit max-w-sm px-6 text-center text-silver">{error}</p>}
      </div>
      <div className="flex items-center justify-between gap-3 p-5">
        <button onClick={onClose} className="btn btn-ghost btn-sm">Cancel</button>
        <button onClick={snap} disabled={!ready} aria-label="Take photo" className="h-16 w-16 rounded-full border-4 border-bone bg-bone/90 transition active:scale-90 disabled:opacity-30" />
        <button onClick={() => setFacing((f) => (f === 'user' ? 'environment' : 'user'))} className="btn btn-ghost btn-sm">Flip camera</button>
      </div>
    </div>
  )
}
