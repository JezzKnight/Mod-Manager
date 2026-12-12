import { useEffect } from 'react'
import { X } from 'lucide-react'

interface Props {
  open: boolean
  src: string | null
  title: string
  onClose: () => void
}

export function LightboxModal({ open, src, title, onClose }: Props) {
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open || !src) return null

  return (
    <div
      className="fixed inset-0 z-[75] flex flex-col items-center justify-center bg-black/82 p-6 backdrop-blur-md"
      onClick={onClose}
    >
      <div className="mb-3 flex w-full max-w-[900px] items-center justify-between text-white/90">
        <span className="truncate text-[13.5px] font-medium">{title}</span>
        <button
          onClick={onClose}
          className="rounded-lg bg-white/10 p-1.5 transition-colors hover:bg-white/20"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
      <img
        src={src}
        alt={title}
        onClick={(e) => e.stopPropagation()}
        className="animate-modal-in max-h-[82vh] max-w-[90vw] rounded-xl object-contain shadow-2xl"
      />
    </div>
  )
}
