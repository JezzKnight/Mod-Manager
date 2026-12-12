import { ConfirmDelete } from '../components/ConfirmDelete'
import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Archive,
  CheckSquare,
  Folder,
  FolderInput,
  FolderOpen,
  PackageOpen,
  RefreshCw,
  Square,
  Trash2,
  X,
} from 'lucide-react'
import { api } from '../api'
import type { CharacterInfo, GameInfo, RepoItem } from '../types'

interface Props {
  games: GameInfo[]
  repoFolder: string
  onChanged: () => void
  onOpenSettings: () => void
  onToast: (type: 'success' | 'error' | 'info', title: string, message?: string) => void
}

function formatSize(bytes: number): string {
  if (!bytes) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function RepositoryPage({ games, repoFolder, onChanged, onOpenSettings, onToast }: Props) {
  const [items, setItems] = useState<RepoItem[]>([])
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [loading, setLoading] = useState(false)
  const [confirm, setConfirm] = useState(false)
  const [busy, setBusy] = useState(false)

  // Move picker modal
  const [pickerOpen, setPickerOpen] = useState(false)
  const configuredGames = useMemo(() => games.filter((g) => g.enabled && g.folder), [games])
  const [pickerGame, setPickerGame] = useState('')
  const [pickerChars, setPickerChars] = useState<CharacterInfo[]>([])

  useEffect(() => {
    if (!pickerGame && configuredGames.length > 0) {
      setPickerGame(configuredGames[0].name)
    }
  }, [configuredGames, pickerGame])

  useEffect(() => {
    if (!pickerOpen || !pickerGame) return
    const close = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setPickerOpen(false)
    }
    window.addEventListener('keydown', close)
    let cancelled = false
    setPickerChars([])
    api
      .getCharacters(pickerGame, false)
      .then((list) => {
        if (!cancelled) setPickerChars(list)
      })
      .catch((e) => {
        if (!cancelled) onToast('error', '读取角色失败', String(e))
      })
    return () => {
      window.removeEventListener('keydown', close)
      cancelled = true
    }
  }, [pickerOpen, pickerGame, onToast])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const list = await api.listRepo()
      setItems(list)
      setSelected(new Set())
    } catch (err) {
      onToast('error', '读取仓库失败', String(err))
    } finally {
      setLoading(false)
    }
  }, [onToast])

  useEffect(() => {
    load()
  }, [load, repoFolder])

  const selectedItems = useMemo(() => items.filter((i) => selected.has(i.path)), [items, selected])
  const hasArchive = selectedItems.some((i) => i.isArchive)
  const hasAny = selectedItems.length > 0

  function toggleSelect(path: string) {
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(path)) next.delete(path)
      else next.add(path)
      return next
    })
  }

  async function handleExtract() {
    const archives = selectedItems.filter((i) => i.isArchive).map((i) => i.path)
    if (!archives.length) return
    setBusy(true)
    try {
      const res = await api.extractRepoItems(archives)
      if (res.succeeded.length) {
        onToast('success', '解压完成', `已解压 ${res.succeeded.length} 个压缩包`)
      }
      if (res.failed.length) {
        onToast('error', '部分解压失败', res.failed.join('；'))
      }
      await load()
    } catch (err) {
      onToast('error', '解压失败', String(err))
    } finally {
      setBusy(false)
    }
  }

  async function handleMoveTo(charPath: string, charName: string) {
    const paths = selectedItems.map((i) => i.path)
    if (!paths.length) return
    setPickerOpen(false)
    setBusy(true)
    try {
      const res = await api.moveRepoItems(paths, charPath)
      if (res.succeeded.length) {
        onToast('success', `已移动到「${charName}」`, `${res.succeeded.length} 项`)
        onChanged()
      }
      if (res.failed.length) {
        onToast('error', '部分移动失败', res.failed.join('；'))
      }
      await load()
    } catch (err) {
      onToast('error', '移动失败', String(err))
    } finally {
      setBusy(false)
    }
  }

  async function handleDelete() {
    const paths = selectedItems.map((i) => i.path)
    if (!paths.length) return
    setBusy(true)
    try {
      const res = await api.deleteRepoItems(paths)
      if (res.failed.length) onToast('error', '部分删除失败', res.failed.join('；'))
      if (res.succeeded.length)
        onToast('info', '已删除仓库项目', `共移除 ${res.succeeded.length} 项`)
      await load()
    } catch (err) {
      onToast('error', '删除失败', String(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
      <div
        className="flex flex-wrap items-center justify-between gap-3 border-b px-6 py-4"
        style={{ borderColor: 'var(--border)' }}
      >
        <div className="min-w-0">
          <h1 className="text-[22px] font-semibold tracking-tight">模组仓库</h1>
          <p className="mt-0.5 truncate text-[12px]" style={{ color: 'var(--text-muted)' }}>
            {repoFolder || '尚未配置仓库目录'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {items.length > 0 && (
            <button
              className="control"
              onClick={() =>
                setSelected(new Set(selected.size === items.length ? [] : items.map((i) => i.path)))
              }
            >
              {selected.size === items.length ? '取消全选' : '全选'}
            </button>
          )}
          <button
            onClick={() => setPickerOpen(true)}
            disabled={!hasAny || busy || configuredGames.length === 0}
            className="flex h-8 items-center gap-1.5 rounded-lg border px-3 text-[12px] font-medium transition-colors hover:bg-[var(--bg-subtle-hover)] disabled:opacity-40"
            style={{
              background: 'var(--bg-panel)',
              borderColor: 'var(--border)',
              color: 'var(--text)',
            }}
          >
            <FolderInput className="h-3.5 w-3.5" />
            <span>移动到角色</span>
          </button>

          <button
            onClick={handleExtract}
            disabled={!hasArchive || busy}
            className="flex h-8 items-center gap-1.5 rounded-lg px-3 text-[12px] font-semibold transition-opacity disabled:opacity-40"
            style={{ background: 'var(--accent-solid)', color: 'var(--accent-solid-text)' }}
          >
            <PackageOpen className="h-3.5 w-3.5" />
            <span>解压选中</span>
          </button>

          <button
            onClick={() => setConfirm(true)}
            disabled={!hasAny || busy}
            className="flex h-8 items-center gap-1.5 rounded-lg border px-3 text-[12px] font-medium transition-colors hover:bg-red-500/15 hover:text-red-400 disabled:opacity-40"
            style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
          >
            <Trash2 className="h-3.5 w-3.5" />
            <span>删除</span>
          </button>

          <button
            onClick={() => repoFolder && api.openFolder(repoFolder)}
            disabled={!repoFolder}
            title="打开仓库目录"
            className="grid h-8 w-8 place-items-center rounded-lg border hover:bg-[var(--bg-subtle-hover)] disabled:opacity-40"
            style={{
              background: 'var(--bg-panel)',
              borderColor: 'var(--border)',
              color: 'var(--text-dim)',
            }}
          >
            <FolderOpen className="h-3.5 w-3.5" />
          </button>

          <button
            onClick={load}
            title="刷新"
            className="grid h-8 w-8 place-items-center rounded-lg border hover:bg-[var(--bg-subtle-hover)]"
            style={{
              background: 'var(--bg-panel)',
              borderColor: 'var(--border)',
              color: 'var(--text-dim)',
            }}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4">
        {!repoFolder ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <p className="text-[13.5px] font-medium">尚未设置仓库文件夹</p>
            <button
              onClick={onOpenSettings}
              className="mt-3 rounded-lg px-4 py-1.5 text-[12.5px] font-semibold"
              style={{ background: 'var(--accent-solid)', color: 'var(--accent-solid-text)' }}
            >
              前往设置目录
            </button>
          </div>
        ) : items.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <p className="text-[13.5px] font-medium">仓库为空</p>
            <p className="mt-1 text-[12px]" style={{ color: 'var(--text-muted)' }}>
              可将待安装的压缩包或解压后的 MOD 文件夹放入仓库目录集中整理
            </p>
          </div>
        ) : (
          <div
            className="overflow-hidden rounded-2xl border"
            style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
          >
            {items.map((item) => {
              const checked = selected.has(item.path)
              return (
                <div
                  key={item.path}
                  onClick={() => toggleSelect(item.path)}
                  className="flex cursor-pointer items-center gap-3 border-b px-4 py-2.5 text-[13px] last:border-b-0 transition-colors hover:bg-[var(--bg-subtle)]"
                  style={{
                    borderColor: 'var(--border-subtle)',
                    background: checked ? 'var(--bg-subtle-hover)' : 'transparent',
                  }}
                >
                  {checked ? (
                    <CheckSquare
                      className="h-4 w-4 shrink-0"
                      style={{ color: 'var(--game-accent)' }}
                    />
                  ) : (
                    <Square className="h-4 w-4 shrink-0" style={{ color: 'var(--text-muted)' }} />
                  )}

                  {item.isDir ? (
                    <Folder className="h-4 w-4 shrink-0 text-amber-400" />
                  ) : (
                    <Archive
                      className="h-4 w-4 shrink-0"
                      style={{ color: item.isArchive ? 'var(--game-accent)' : 'var(--text-muted)' }}
                    />
                  )}

                  <span className="min-w-0 flex-1 truncate font-medium">{item.name}</span>

                  {item.isArchive && (
                    <span
                      className="rounded-full px-2 py-0.5 text-[10.5px] font-medium"
                      style={{ background: 'var(--bg-subtle)', color: 'var(--text-dim)' }}
                    >
                      压缩包
                    </span>
                  )}
                  <span
                    className="w-20 text-right text-[11.5px] tabular-nums"
                    style={{ color: 'var(--text-muted)' }}
                  >
                    {item.isDir ? '文件夹' : formatSize(item.size)}
                  </span>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {confirm && (
        <ConfirmDelete
          title={'永久删除 ' + selectedItems.length + ' 项？'}
          detail={'包含文件夹中的全部内容。' + selectedItems.map((i) => i.name).join('、')}
          onClose={() => setConfirm(false)}
          onConfirm={handleDelete}
        />
      )}
      {/* Character Target Picker Modal */}
      {pickerOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 grid place-items-center bg-black/55 p-4 backdrop-blur-[2px]"
          onMouseDown={(e) => e.target === e.currentTarget && setPickerOpen(false)}
        >
          <div
            className="animate-modal-in flex w-[520px] max-w-full flex-col overflow-hidden rounded-2xl border p-5"
            style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-strong)' }}
          >
            <div className="flex items-center justify-between">
              <h3 className="text-[15px] font-semibold">
                移动 {selectedItems.length} 项到角色目录
              </h3>
              <button
                onClick={() => setPickerOpen(false)}
                className="rounded-lg p-1 hover:bg-[var(--bg-subtle-hover)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-3 flex flex-wrap gap-1.5">
              {configuredGames.map((g) => (
                <button
                  key={g.name}
                  onClick={() => setPickerGame(g.name)}
                  className="rounded-full border px-3 py-1 text-[11.5px] font-medium"
                  style={{
                    background: pickerGame === g.name ? 'var(--accent-solid)' : 'var(--bg-subtle)',
                    color: pickerGame === g.name ? 'var(--accent-solid-text)' : 'var(--text-dim)',
                    borderColor: 'var(--border)',
                  }}
                >
                  {g.name}
                </button>
              ))}
            </div>

            <div className="mt-3 grid max-h-[300px] grid-cols-3 gap-2 overflow-y-auto pr-1 sm:grid-cols-4">
              {pickerChars.map((c) => (
                <button
                  key={c.name}
                  onClick={() => handleMoveTo(c.path, c.name)}
                  className="flex flex-col items-center gap-1.5 rounded-xl border p-2.5 text-center transition-colors hover:bg-[var(--bg-subtle-hover)]"
                  style={{ borderColor: 'var(--border)' }}
                >
                  {c.iconUrl ? (
                    <img
                      src={c.iconUrl}
                      alt={c.name}
                      className="h-11 w-11 rounded-full object-cover"
                    />
                  ) : (
                    <div
                      className="grid h-11 w-11 place-items-center rounded-full text-[13px] font-semibold"
                      style={{ background: 'var(--bg-subtle)', color: 'var(--text-dim)' }}
                    >
                      {c.name.slice(0, 1).toUpperCase()}
                    </div>
                  )}
                  <span className="w-full truncate text-[11.5px] font-medium">{c.name}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
