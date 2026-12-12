import { useEffect, useState } from 'react'
import { Check, Keyboard, Pencil, X } from 'lucide-react'
import { api } from '../api'
import type { ModEntry, ShortcutEntry } from '../types'

interface Props {
  targetMod: ModEntry
  onClose: () => void
  onToast: (type: 'success' | 'error' | 'info', title: string, message?: string) => void
}

function keyEventToHuman(e: KeyboardEvent): string | null {
  if (['Control', 'Shift', 'Alt', 'Meta'].includes(e.key)) {
    return null
  }
  const mods: string[] = []
  if (e.ctrlKey) mods.push('Ctrl')
  if (e.shiftKey) mods.push('Shift')
  if (e.altKey) mods.push('Alt')

  const specialMap: Record<string, string> = {
    ArrowUp: '↑',
    ArrowDown: '↓',
    ArrowLeft: '←',
    ArrowRight: '→',
    ' ': 'Space',
    Enter: 'Enter',
    Escape: 'Esc',
    Tab: 'Tab',
    Backspace: 'Backspace',
    Delete: 'Del',
    Insert: 'Insert',
    Home: 'Home',
    End: 'End',
    PageUp: 'PgUp',
    PageDown: 'PgDn',
  }

  let main = specialMap[e.key]
  if (!main) {
    if (/^Digit[0-9]$/.test(e.code)) {
      main = e.code.slice(-1)
    } else if (e.code.startsWith('Numpad') && e.code.length === 7 && /\d/.test(e.code[6])) {
      main = `Num${e.code[6]}`
    } else if (/^F\d{1,2}$/i.test(e.key)) {
      main = e.key.toUpperCase()
    } else if (e.key.length === 1) {
      main = e.key.toLowerCase()
    } else {
      main = e.key
    }
  }

  return [...mods, main].join('+')
}

export function ShortcutPanel({ targetMod, onClose, onToast }: Props) {
  const [version, reload] = useState(0)
  const [shortcuts, setShortcuts] = useState<ShortcutEntry[]>([])
  const [loading, setLoading] = useState(false)
  const [editingIdx, setEditingIdx] = useState<number | null>(null)
  const [draftKey, setDraftKey] = useState('')
  const [recording, setRecording] = useState(false)

  useEffect(() => {
    setEditingIdx(null)
    setRecording(false)
    let cancelled = false
    setLoading(true)
    api
      .getShortcuts(targetMod.path)
      .then((list) => {
        if (!cancelled) setShortcuts(list)
      })
      .catch((e) => {
        if (!cancelled) onToast('error', '读取快捷键失败', String(e))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [targetMod.path, version, onToast])

  useEffect(() => {
    if (!recording || editingIdx === null) return
    const onKeyDown = (e: KeyboardEvent) => {
      e.preventDefault()
      e.stopPropagation()
      if (e.key === 'Escape') {
        setRecording(false)
        setEditingIdx(null)
        return
      }
      const combo = keyEventToHuman(e)
      if (combo) {
        setDraftKey(combo)
        setRecording(false)
      }
    }
    window.addEventListener('keydown', onKeyDown, true)
    return () => window.removeEventListener('keydown', onKeyDown, true)
  }, [recording, editingIdx])

  async function saveShortcut(sc: ShortcutEntry) {
    const val = draftKey.trim()
    if (!val || val === sc.key) {
      setEditingIdx(null)
      return
    }
    try {
      await api.updateShortcut(sc.iniPath, sc.sectionIndex, sc.sectionName, sc.rawKey, val)
      setShortcuts((prev) =>
        prev.map((item, i) => (i === editingIdx ? { ...item, key: val } : item)),
      )
      setEditingIdx(null)
      onToast('success', '快捷键已写回 INI', `${sc.label} → ${val}`)
      reload((v) => v + 1)
    } catch (err) {
      onToast('error', '快捷键修改失败', String(err))
    }
  }

  return (
    <aside
      className="flex w-[340px] h-full shrink-0 flex-col border-l"
      style={{
        background: 'var(--bg-panel)',
        borderColor: 'var(--border)',
      }}
    >
      <div
        className="flex items-center justify-between border-b px-4 py-3"
        style={{ borderColor: 'var(--border)' }}
      >
        <div className="flex items-center gap-2">
          <Keyboard className="h-4 w-4" style={{ color: 'var(--text-dim)' }} />
          <span className="text-[12.5px] font-semibold">快捷键</span>
        </div>
        <span className="truncate text-xs max-w-36" title={targetMod.displayName}>
          {targetMod.displayName}
        </span>
        <button title="关闭快捷键" className="icon" onClick={onClose}>
          <X size={17} />
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto p-3">
        {loading ? (
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-9 animate-pulse rounded-lg"
                style={{ background: 'var(--bg-subtle)' }}
              />
            ))}
          </div>
        ) : shortcuts.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center px-4 text-center">
            <p className="text-[12px]" style={{ color: 'var(--text-muted)' }}>
              该 MOD 的 INI 中未解析到快捷键
            </p>
          </div>
        ) : (
          <div className="space-y-1.5">
            <div
              className="mb-2 truncate rounded-lg px-2.5 py-1.5 text-[11px] font-medium"
              style={{ background: 'var(--bg-subtle)', color: 'var(--text-dim)' }}
              title={targetMod.displayName}
            >
              {targetMod.displayName}
            </div>

            {shortcuts.map((sc, idx) => {
              const isEditing = editingIdx === idx
              const parts = sc.key.split('+').filter(Boolean)

              return (
                <div
                  key={`${sc.label}-${sc.key}-${idx}`}
                  className="rounded-xl border px-3 py-2 transition-colors"
                  style={{
                    background: isEditing ? 'var(--bg-card-hover)' : 'var(--bg-card)',
                    borderColor: isEditing ? 'var(--border-strong)' : 'var(--border-subtle)',
                  }}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className="min-w-0 truncate text-[12px] font-medium"
                      style={{ color: 'var(--text-dim)' }}
                      title={sc.label}
                    >
                      {sc.label}
                    </span>

                    {!isEditing && (
                      <button
                        onClick={() => {
                          setEditingIdx(idx)
                          setDraftKey(sc.key)
                          setRecording(true)
                        }}
                        title="点击录制新快捷键"
                        className="group flex shrink-0 items-center gap-1 rounded-md px-1 py-0.5 transition-colors hover:bg-[var(--bg-subtle-hover)]"
                      >
                        {parts.map((p, pi) => (
                          <kbd key={pi} className="kbd-cap">
                            {p}
                          </kbd>
                        ))}
                        <Pencil className="ml-0.5 h-3 w-3 opacity-0 transition-opacity group-hover:opacity-60" />
                      </button>
                    )}
                  </div>

                  {isEditing && (
                    <div className="mt-2 space-y-1.5">
                      <div className="flex items-center gap-1.5">
                        <input
                          value={recording ? '请直接按下快捷键…' : draftKey}
                          readOnly={recording}
                          onChange={(e) => setDraftKey(e.target.value)}
                          onClick={() => setRecording(true)}
                          className="min-w-0 flex-1 rounded-lg border px-2 py-1 text-[11.5px] font-mono outline-none"
                          style={{
                            background: 'var(--bg-input)',
                            borderColor: recording ? 'var(--game-accent)' : 'var(--border)',
                            color: recording ? 'var(--game-accent)' : 'var(--text)',
                          }}
                        />
                        <button
                          onClick={() => setRecording((r) => !r)}
                          className="rounded-md border px-2 py-1 text-[10.5px]"
                          style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
                        >
                          {recording ? '手输' : '录制'}
                        </button>
                      </div>
                      <div className="flex justify-end gap-1">
                        <button
                          onClick={() => {
                            setEditingIdx(null)
                            setRecording(false)
                          }}
                          className="rounded-md p-1 hover:bg-[var(--bg-subtle-hover)]"
                          style={{ color: 'var(--text-muted)' }}
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => saveShortcut(sc)}
                          className="rounded-md p-1 hover:bg-[var(--bg-subtle-hover)]"
                          style={{ color: 'var(--status-on)' }}
                        >
                          <Check className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </aside>
  )
}
