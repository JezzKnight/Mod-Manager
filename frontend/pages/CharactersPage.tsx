import { ConfirmDelete } from '../components/ConfirmDelete'
import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Eye,
  EyeOff,
  FileJson,
  FolderOpen,
  ImagePlus,
  Pencil,
  Plus,
  Search,
  Trash2,
} from 'lucide-react'
import { api } from '../api'
import type { CharacterInfo, GameInfo } from '../types'

interface Props {
  games: GameInfo[]
  activeGame: string
  onSelectGame: (name: string) => void
  onChanged: () => void
  onToast: (type: 'success' | 'error' | 'info', title: string, message?: string) => void
}

export function CharactersPage({ games, activeGame, onSelectGame, onChanged, onToast }: Props) {
  const enabledGames = useMemo(() => games.filter((g) => g.enabled), [games])
  const game = activeGame
  const [chars, setChars] = useState<CharacterInfo[]>([])
  const [loading, setLoading] = useState(false)
  const [query, setQuery] = useState('')
  const [newModal, setNewModal] = useState(false)
  const [newName, setNewName] = useState('')
  const [renameTarget, setRenameTarget] = useState<CharacterInfo | null>(null)
  const [renameVal, setRenameVal] = useState('')
  const [deleteTarget, setDeleteTarget] = useState<CharacterInfo | null>(null)

  const load = useCallback(async () => {
    if (!game) return
    setLoading(true)
    try {
      const list = await api.getCharacters(game, true)
      setChars(list)
    } catch (err) {
      onToast('error', '加载角色失败', String(err))
    } finally {
      setLoading(false)
    }
  }, [game, onToast])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    const dismiss = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setNewModal(false)
        setRenameTarget(null)
      }
    }
    window.addEventListener('keydown', dismiss)
    return () => window.removeEventListener('keydown', dismiss)
  }, [])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return chars
    return chars.filter((c) => c.name.toLowerCase().includes(q))
  }, [chars, query])

  async function handleCreate() {
    const trimmed = newName.trim()
    if (!trimmed) return
    try {
      await api.createCharacter(game, trimmed)
      setNewModal(false)
      setNewName('')
      await load()
      onChanged()
      onToast('success', '已创建角色', trimmed)
    } catch (err) {
      onToast('error', '创建失败', String(err))
    }
  }

  async function handleRename() {
    if (!renameTarget) return
    const trimmed = renameVal.trim()
    if (!trimmed || trimmed === renameTarget.name) {
      setRenameTarget(null)
      return
    }
    try {
      await api.renameCharacter(game, renameTarget.name, trimmed)
      setRenameTarget(null)
      await load()
      onChanged()
      onToast('success', '角色已重命名', `${renameTarget.name} → ${trimmed}`)
    } catch (err) {
      onToast('error', '重命名失败', String(err))
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return
    try {
      await api.deleteCharacter(game, deleteTarget.name)
      setDeleteTarget(null)
      await load()
      onChanged()
      onToast('info', '已删除角色目录', deleteTarget.name)
    } catch (err) {
      onToast('error', '删除失败', String(err))
    }
  }

  async function handleImportJson() {
    const path = await api.pickJson()
    if (!path) return
    try {
      const res = await api.importCharactersJson(game, path)
      await load()
      onChanged()
      if (res.errors.length) onToast('error', '以下名称未导入', res.errors.join('、'))
      onToast('success', '批量导入完成', `共 ${res.total} 个名称，新建 ${res.created} 个角色文件夹`)
    } catch (err) {
      onToast('error', 'JSON 导入失败', String(err))
    }
  }

  async function handlePickAvatar(c: CharacterInfo) {
    const path = await api.pickImage(`选择 ${c.name} 头像`)
    if (!path) return
    try {
      await api.importCharacterAvatar(game, c.name, path)
      await load()
      onChanged()
      onToast('success', '头像已更新', c.name)
    } catch (err) {
      onToast('error', '导入头像失败', String(err))
    }
  }

  async function handleToggleHidden(c: CharacterInfo) {
    const next = !c.hidden
    setChars((prev) =>
      prev.map((item) => (item.name === c.name ? { ...item, hidden: next } : item)),
    )
    try {
      await api.toggleCharacterHidden(game, c.name, next)
      onChanged()
    } catch (err) {
      onToast('error', '操作失败', String(err))
      load()
    }
  }

  return (
    <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
      <div
        className="flex flex-wrap items-center justify-between gap-3 border-b px-6 py-4"
        style={{ borderColor: 'var(--border)' }}
      >
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">角色管理</h1>
          <p className="mt-0.5 text-[12px]" style={{ color: 'var(--text-muted)' }}>
            共 {chars.length} 个角色
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            className="flex items-center gap-1 rounded-xl border p-1"
            style={{ borderColor: 'var(--border)', background: 'var(--bg-panel)' }}
          >
            {enabledGames.map((g) => {
              const active = g.name === game
              return (
                <button
                  key={g.name}
                  onClick={() => onSelectGame(g.name)}
                  className="rounded-lg px-2.5 py-1 text-[12px] font-medium transition-colors"
                  style={{
                    background: active ? 'var(--accent-solid)' : 'transparent',
                    color: active ? 'var(--accent-solid-text)' : 'var(--text-dim)',
                  }}
                >
                  {g.name}
                </button>
              )
            })}
          </div>

          <div
            className="flex h-8 w-[180px] items-center gap-1.5 rounded-lg border px-2.5"
            style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
          >
            <Search className="h-3.5 w-3.5" style={{ color: 'var(--text-muted)' }} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="筛选角色…"
              className="w-full bg-transparent text-[12px] outline-none"
            />
          </div>

          <button
            onClick={handleImportJson}
            className="flex h-8 items-center gap-1.5 rounded-lg border px-3 text-[12px] font-medium transition-colors hover:bg-[var(--bg-subtle-hover)]"
            style={{
              background: 'var(--bg-panel)',
              borderColor: 'var(--border)',
              color: 'var(--text-dim)',
            }}
          >
            <FileJson className="h-3.5 w-3.5" />
            <span>导入 JSON</span>
          </button>

          <button
            onClick={() => {
              setNewName('')
              setNewModal(true)
            }}
            className="flex h-8 items-center gap-1.5 rounded-lg px-3 text-[12px] font-semibold"
            style={{
              background: 'var(--accent-solid)',
              color: 'var(--accent-solid-text)',
            }}
          >
            <Plus className="h-3.5 w-3.5" />
            <span>新建角色</span>
          </button>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4">
        <div
          className="overflow-hidden rounded-2xl border"
          style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
        >
          {loading ? (
            <div className="p-8 text-center text-[12.5px]" style={{ color: 'var(--text-muted)' }}>
              正在扫描角色目录…
            </div>
          ) : filtered.length === 0 ? (
            <div className="p-12 text-center text-[12.5px]" style={{ color: 'var(--text-muted)' }}>
              {query ? '没有匹配的角色' : '暂无角色目录，请检查游戏目录或新建角色'}
            </div>
          ) : (
            <table className="w-full border-collapse text-left text-[13px]">
              <thead>
                <tr
                  className="border-b text-[11px] font-semibold uppercase tracking-wider"
                  style={{ borderColor: 'var(--border)', color: 'var(--text-muted)' }}
                >
                  <th className="px-4 py-3">角色</th>
                  <th className="px-4 py-3">模组数量</th>
                  <th className="px-4 py-3">主页显示</th>
                  <th className="px-4 py-3 text-right">操作</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((c) => (
                  <tr
                    key={c.name}
                    className="border-b last:border-b-0 transition-colors hover:bg-[var(--bg-subtle)]"
                    style={{ borderColor: 'var(--border-subtle)' }}
                  >
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-3">
                        <button
                          onClick={() => handlePickAvatar(c)}
                          title="点击更换头像"
                          className="group relative h-10 w-10 shrink-0 overflow-hidden rounded-full border"
                          style={{ borderColor: 'var(--border)' }}
                        >
                          {c.iconUrl ? (
                            <img
                              src={c.iconUrl}
                              alt={c.name}
                              className="h-full w-full object-cover"
                            />
                          ) : (
                            <div
                              className="grid h-full w-full place-items-center text-[13px] font-semibold"
                              style={{ background: 'var(--bg-subtle)', color: 'var(--text-dim)' }}
                            >
                              {c.name.slice(0, 1).toUpperCase()}
                            </div>
                          )}
                        </button>
                        <div>
                          <div className="font-medium">{c.name}</div>
                          <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                            {c.enabledCount > 0 ? `${c.enabledCount} 个启用` : '全部未启用'}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-2.5 tabular-nums" style={{ color: 'var(--text-dim)' }}>
                      {c.modCount}
                    </td>
                    <td className="px-4 py-2.5">
                      <button
                        onClick={() => handleToggleHidden(c)}
                        className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11.5px] font-medium transition-colors"
                        style={{
                          background: !c.hidden ? 'var(--status-on-bg)' : 'var(--bg-subtle)',
                          borderColor: !c.hidden ? 'transparent' : 'var(--border)',
                          color: !c.hidden ? 'var(--status-on)' : 'var(--text-muted)',
                        }}
                      >
                        {!c.hidden ? (
                          <>
                            <Eye className="h-3.5 w-3.5" />
                            <span>显示中</span>
                          </>
                        ) : (
                          <>
                            <EyeOff className="h-3.5 w-3.5" />
                            <span>已隐藏</span>
                          </>
                        )}
                      </button>
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => {
                            setRenameTarget(c)
                            setRenameVal(c.name)
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11.5px] hover:bg-[var(--bg-subtle-hover)]"
                          style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
                        >
                          <Pencil className="h-3 w-3" />
                          <span>重命名</span>
                        </button>
                        <button
                          onClick={() => handlePickAvatar(c)}
                          className="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11.5px] hover:bg-[var(--bg-subtle-hover)]"
                          style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
                        >
                          <ImagePlus className="h-3 w-3" />
                          <span>头像</span>
                        </button>
                        <button
                          onClick={() => api.openFolder(c.path)}
                          title="打开目录"
                          className="rounded-lg border p-1.5 hover:bg-[var(--bg-subtle-hover)]"
                          style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
                        >
                          <FolderOpen className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => setDeleteTarget(c)}
                          title="删除角色"
                          className="rounded-lg border p-1.5 hover:bg-red-500/15 hover:text-red-400"
                          style={{ borderColor: 'var(--border)', color: 'var(--text-muted)' }}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Create Character Modal */}
      {newModal && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 grid place-items-center bg-black/55 p-4 backdrop-blur-[2px]"
          onMouseDown={(e) => e.target === e.currentTarget && setNewModal(false)}
        >
          <div
            className="animate-modal-in w-[380px] rounded-2xl border p-5"
            style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-strong)' }}
          >
            <h3 className="text-[15px] font-semibold">新建角色 ({game})</h3>
            <input
              autoFocus
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => !e.nativeEvent.isComposing && e.key === 'Enter' && handleCreate()}
              placeholder="输入角色文件夹名称"
              className="mt-3 w-full rounded-lg border px-3 py-2 text-[13px] outline-none focus:border-[var(--game-accent)]"
              style={{ background: 'var(--bg-input)', borderColor: 'var(--border)' }}
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={() => setNewModal(false)}
                className="rounded-lg border px-3.5 py-1.5 text-[12.5px]"
                style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
              >
                取消
              </button>
              <button
                onClick={handleCreate}
                className="rounded-lg px-4 py-1.5 text-[12.5px] font-semibold"
                style={{ background: 'var(--accent-solid)', color: 'var(--accent-solid-text)' }}
              >
                创建
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Rename Modal */}
      {renameTarget && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 grid place-items-center bg-black/55 p-4 backdrop-blur-[2px]"
          onMouseDown={(e) => e.target === e.currentTarget && setRenameTarget(null)}
        >
          <div
            className="animate-modal-in w-[380px] rounded-2xl border p-5"
            style={{ background: 'var(--bg-elevated)', borderColor: 'var(--border-strong)' }}
          >
            <h3 className="text-[15px] font-semibold">重命名：{renameTarget.name}</h3>
            <input
              autoFocus
              value={renameVal}
              onChange={(e) => setRenameVal(e.target.value)}
              onKeyDown={(e) => !e.nativeEvent.isComposing && e.key === 'Enter' && handleRename()}
              className="mt-3 w-full rounded-lg border px-3 py-2 text-[13px] outline-none focus:border-[var(--game-accent)]"
              style={{ background: 'var(--bg-input)', borderColor: 'var(--border)' }}
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={() => setRenameTarget(null)}
                className="rounded-lg border px-3.5 py-1.5 text-[12.5px]"
                style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
              >
                取消
              </button>
              <button
                onClick={handleRename}
                className="rounded-lg px-4 py-1.5 text-[12.5px] font-semibold"
                style={{ background: 'var(--accent-solid)', color: 'var(--accent-solid-text)' }}
              >
                确认
              </button>
            </div>
          </div>
        </div>
      )}

      {deleteTarget && (
        <ConfirmDelete
          title="删除角色文件夹？"
          detail={
            '将永久删除「' +
            deleteTarget.name +
            '」及其中的 ' +
            deleteTarget.modCount +
            ' 个模组和其他文件。'
          }
          onClose={() => setDeleteTarget(null)}
          onConfirm={handleDelete}
        />
      )}
    </div>
  )
}
