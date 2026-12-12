import { getCurrentWebview } from '@tauri-apps/api/webview'
import { useCallback, useEffect, useState, useRef } from 'react'
import { Clipboard, ImagePlus, Upload, X } from 'lucide-react'
import { api } from '../api'
import type { ModEntry } from '../types'

interface Props {
  open: boolean
  game: string
  character: string
  mod: ModEntry | null
  onClose: () => void
  onSaved: (updated: ModEntry) => void
  onError: (msg: string) => void
}

export function PreviewImportModal({
  open,
  game,
  character,
  mod,
  onClose,
  onSaved,
  onError,
}: Props) {
  const picker = useRef<HTMLInputElement>(null)
  const [dataUrl, setDataUrl] = useState<string>('')
  const [filePath, setFilePath] = useState('')
  const [dragging, setDragging] = useState(false)
  const [saving, setSaving] = useState(false)
  const [localError, setLocalError] = useState('')

  useEffect(() => {
    if (open) {
      setDataUrl('')
      setFilePath('')
      setDragging(false)
      setSaving(false)
      setLocalError('')
    }
  }, [open, mod?.folderName])

  const readFile = useCallback((file: File | undefined | null) => {
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setLocalError('请选择图片文件（PNG / JPG / WebP 等）')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      setFilePath('')
      setDataUrl(String(reader.result))
      setLocalError('')
    }
    reader.onerror = () => setLocalError('读取图片失败')
    reader.readAsDataURL(file)
  }, [])

  useEffect(() => {
    if (!open) return
    const onPaste = (e: ClipboardEvent) => {
      const items = e.clipboardData?.items
      if (!items) return
      for (const item of items) {
        if (item.type.startsWith('image/')) {
          readFile(item.getAsFile())
          e.preventDefault()
          return
        }
      }
    }
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('paste', onPaste)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      window.removeEventListener('paste', onPaste)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [open, onClose, readFile])

  function choose(path: string) {
    if (!/\.(png|jpe?g|webp|gif|bmp)$/i.test(path)) {
      setLocalError('请选择图片文件')
      return
    }
    setLocalError('')
    setDataUrl('')
    setFilePath(path)
  }
  useEffect(() => {
    if (!open) return
    const off = getCurrentWebview().onDragDropEvent(({ payload }) => {
      setDragging(payload.type === 'enter' || payload.type === 'over')
      if (payload.type === 'drop' && payload.paths[0]) choose(payload.paths[0])
    })
    return () => {
      off.then((fn) => fn())
    }
  }, [open])

  function handlePickNative() {
    picker.current?.click()
  }

  async function handlePasteClick() {
    try {
      const items = await navigator.clipboard.read()
      for (const item of items) {
        const type = item.types.find((t) => t.startsWith('image/'))
        if (type) {
          const blob = await item.getType(type)
          readFile(new File([blob], 'clipboard.png', { type }))
          return
        }
      }
      setLocalError('剪贴板里没有图片')
    } catch {
      setLocalError('可直接按 Ctrl+V 粘贴剪贴板图片')
    }
  }

  async function handleSaveDataUrl() {
    if (!mod || (!dataUrl && !filePath)) return
    setSaving(true)
    try {
      const updated = await api.importPreview(game, character, mod.folderName, {
        dataUrl: dataUrl || undefined,
        filePath: filePath || undefined,
      })
      onSaved(updated)
      onClose()
    } catch (err) {
      onError(String(err))
    } finally {
      setSaving(false)
    }
  }

  if (!open || !mod) return null

  const currentImg = mod.previewFullUrl || mod.previewUrl

  return (
    <div
      aria-modal="true"
      role="dialog"
      className="fixed inset-0 z-50 grid place-items-center bg-black/55 p-4 backdrop-blur-[3px]"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose()
      }}
    >
      <div
        className="animate-modal-in w-[480px] max-w-full rounded-2xl border p-5"
        style={{
          background: 'var(--bg-elevated)',
          borderColor: 'var(--border-strong)',
          boxShadow: 'var(--shadow-float)',
        }}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-[15px] font-semibold">更换预览图</h2>
            <p className="mt-0.5 truncate text-[12px]" style={{ color: 'var(--text-dim)' }}>
              {mod.displayName}
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 transition-colors hover:bg-[var(--bg-subtle-hover)]"
            style={{ color: 'var(--text-muted)' }}
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <input
          type="file"
          ref={picker}
          hidden
          accept=".png,.jpeg,.jpg,.bmp,.webp,.gif"
          onChange={(e) => {
            readFile(e.target.files?.[0])
            e.target.value = ''
          }}
        />
        {/* Fixed-height container with absolutely positioned img so tall portraits never clip */}
        <div
          onClick={handlePickNative}
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={(e) => {
            e.preventDefault()
            setDragging(false)
          }}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            readFile(e.dataTransfer?.files?.[0])
          }}
          className="relative mt-4 h-[330px] cursor-pointer overflow-hidden rounded-xl border border-dashed transition-colors"
          style={{
            background: dragging ? 'var(--bg-subtle-hover)' : 'var(--bg-input)',
            borderColor: dragging ? 'var(--game-accent)' : 'var(--border-strong)',
          }}
        >
          {filePath ? (
            <div className="empty px-5 break-all">
              <ImagePlus />
              {filePath}
            </div>
          ) : dataUrl ? (
            <img
              src={dataUrl}
              alt="新预览图"
              className="absolute inset-2.5 h-[calc(100%-20px)] w-[calc(100%-20px)] object-contain"
            />
          ) : currentImg ? (
            <img
              src={currentImg}
              alt="当前预览图"
              className="absolute inset-2.5 h-[calc(100%-20px)] w-[calc(100%-20px)] object-contain opacity-45"
            />
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
              <ImagePlus className="h-8 w-8 opacity-40" />
              <span className="text-[12.5px]" style={{ color: 'var(--text-muted)' }}>
                点击选择图片，或直接拖拽 / Ctrl+V 粘贴到此处
              </span>
            </div>
          )}

          {!filePath && (dataUrl || currentImg) && (
            <span
              className="absolute left-2.5 top-2.5 rounded-full border px-2.5 py-0.5 text-[10.5px] font-medium backdrop-blur-md"
              style={{
                background: 'var(--bg-elevated)',
                borderColor: 'var(--border)',
                color: dataUrl ? 'var(--status-on)' : 'var(--text-dim)',
              }}
            >
              {dataUrl ? '待保存新图' : '当前预览'}
            </span>
          )}
        </div>

        <div className="mt-3 flex items-center justify-between gap-2 text-[11.5px]">
          <span style={{ color: 'var(--text-muted)' }}>
            将保存为该 MOD 目录下的 <code className="kbd-cap text-[10px]">preview.png</code>
          </span>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={handlePickNative}
              className="inline-flex items-center gap-1 transition-colors hover:text-[var(--text)]"
              style={{ color: 'var(--text-dim)' }}
            >
              <Upload className="h-3.5 w-3.5" />
              <span>浏览文件</span>
            </button>
            <button
              type="button"
              onClick={handlePasteClick}
              className="inline-flex items-center gap-1 transition-colors hover:text-[var(--text)]"
              style={{ color: 'var(--text-dim)' }}
            >
              <Clipboard className="h-3.5 w-3.5" />
              <span>剪贴板粘贴</span>
            </button>
          </div>
        </div>

        {localError && (
          <p className="mt-2 text-[11.5px]" style={{ color: 'var(--danger)' }}>
            {localError}
          </p>
        )}

        <div className="mt-4 flex justify-end gap-2">
          <button
            onClick={onClose}
            className="rounded-lg border px-3.5 py-1.5 text-[12.5px] font-medium transition-colors hover:bg-[var(--bg-subtle-hover)]"
            style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
          >
            取消
          </button>
          <button
            onClick={handleSaveDataUrl}
            disabled={(!dataUrl && !filePath) || saving}
            className="rounded-lg px-4 py-1.5 text-[12.5px] font-semibold transition-opacity disabled:cursor-not-allowed disabled:opacity-35"
            style={{
              background: 'var(--accent-solid)',
              color: 'var(--accent-solid-text)',
            }}
          >
            {saving ? '保存中…' : '保存预览图'}
          </button>
        </div>
      </div>
    </div>
  )
}
