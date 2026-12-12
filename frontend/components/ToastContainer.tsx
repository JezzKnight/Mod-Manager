import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'
import type { ToastItem } from '../types'

interface Props {
  toasts: ToastItem[]
  onDismiss: (id: string) => void
}

export function ToastContainer({ toasts, onDismiss }: Props) {
  if (toasts.length === 0) return null

  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-[80] flex w-[320px] flex-col gap-2">
      {toasts.map((t) => {
        const Icon = t.type === 'success' ? CheckCircle2 : t.type === 'error' ? AlertCircle : Info
        const iconColor =
          t.type === 'success'
            ? 'var(--status-on)'
            : t.type === 'error'
              ? 'var(--danger)'
              : 'var(--game-accent)'

        return (
          <div
            key={t.id}
            className="animate-panel-in pointer-events-auto flex items-start gap-2.5 rounded-xl border px-3.5 py-2.5 backdrop-blur-md"
            style={{
              background: 'var(--bg-elevated)',
              borderColor: 'var(--border-strong)',
              boxShadow: 'var(--shadow-float)',
            }}
          >
            <Icon className="mt-0.5 h-4 w-4 shrink-0" style={{ color: iconColor }} />
            <div className="min-w-0 flex-1">
              <div className="text-[12.5px] font-semibold leading-snug">{t.title}</div>
              {t.message && (
                <div
                  className="mt-0.5 max-h-28 overflow-y-auto break-words text-[11.5px] leading-snug"
                  style={{ color: 'var(--text-dim)' }}
                >
                  {t.message}
                </div>
              )}
            </div>
            <button
              onClick={() => onDismiss(t.id)}
              className="rounded p-0.5 opacity-60 transition-opacity hover:opacity-100"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )
      })}
    </div>
  )
}
