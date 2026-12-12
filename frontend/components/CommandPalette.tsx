import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Archive,
  FolderCog,
  Gamepad2,
  Layers,
  Moon,
  RefreshCw,
  Search,
  Sun,
  User,
  Users,
} from 'lucide-react'
import type { CharacterInfo, GameInfo, ModEntry, NavTab, ThemeMode } from '../types'

interface Props {
  open: boolean
  games: GameInfo[]
  characters: CharacterInfo[]
  mods: ModEntry[]
  activeGame: string
  theme: ThemeMode
  onClose: () => void
  onSelectGame: (name: string) => void
  onSelectCharacter: (name: string) => void
  onToggleMod: (mod: ModEntry) => void
  onNavigate: (tab: NavTab) => void
  onToggleTheme: () => void
  onTriggerRefresh: () => void
}

interface PaletteAction {
  id: string
  group: string
  title: string
  subtitle?: string
  icon: typeof Search
  badge?: string
  run: () => void
}

export function CommandPalette({
  open,
  games,
  characters,
  mods,
  activeGame,
  theme,
  onClose,
  onSelectGame,
  onSelectCharacter,
  onToggleMod,
  onNavigate,
  onToggleTheme,
  onTriggerRefresh,
}: Props) {
  const [query, setQuery] = useState('')
  const [cursor, setCursor] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (open) {
      setQuery('')
      setCursor(0)
      requestAnimationFrame(() => inputRef.current?.focus())
    }
  }, [open])

  const actions = useMemo<PaletteAction[]>(() => {
    const list: PaletteAction[] = []

    for (const m of mods) {
      list.push({
        id: `mod:${m.folderName}`,
        group: '当前角色 MOD',
        title: m.displayName,
        subtitle: m.disabled ? '点击启用' : '点击禁用',
        badge: m.disabled ? '已禁用' : '已启用',
        icon: Layers,
        run: () => {
          onToggleMod(m)
          onClose()
        },
      })
    }

    for (const c of characters) {
      list.push({
        id: `char:${c.name}`,
        group: `${activeGame} · 角色`,
        title: c.name,
        subtitle: `${c.modCount} 个 MOD${c.enabledCount > 0 ? ` · ${c.enabledCount} 个已启用` : ''}`,
        icon: User,
        run: () => {
          onNavigate('library')
          onSelectCharacter(c.name)
          onClose()
        },
      })
    }

    for (const g of games.filter((x) => x.enabled)) {
      list.push({
        id: `game:${g.name}`,
        group: '切换游戏',
        title: g.name,
        subtitle: g.folder || '未配置目录',
        icon: Gamepad2,
        run: () => {
          onSelectGame(g.name)
          onNavigate('library')
          onClose()
        },
      })
    }

    list.push(
      {
        id: 'act:refresh',
        group: '快捷命令',
        title: '立即重载游戏模组',
        icon: RefreshCw,
        run: () => {
          onTriggerRefresh()
          onClose()
        },
      },
      {
        id: 'act:theme',
        group: '快捷命令',
        title: theme === 'dark' ? '切换为浅色主题' : '切换为深色主题',
        icon: theme === 'dark' ? Sun : Moon,
        run: () => {
          onToggleTheme()
          onClose()
        },
      },
      {
        id: 'nav:chars',
        group: '页面导航',
        title: '打开角色管理',
        icon: Users,
        run: () => {
          onNavigate('characters')
          onClose()
        },
      },
      {
        id: 'nav:repo',
        group: '页面导航',
        title: '打开压缩包仓库',
        icon: Archive,
        run: () => {
          onNavigate('repository')
          onClose()
        },
      },
      {
        id: 'nav:settings',
        group: '页面导航',
        title: '打开设置',
        icon: FolderCog,
        run: () => {
          onNavigate('settings')
          onClose()
        },
      },
    )

    return list
  }, [
    mods,
    characters,
    games,
    activeGame,
    theme,
    onToggleMod,
    onClose,
    onNavigate,
    onSelectCharacter,
    onSelectGame,
    onTriggerRefresh,
    onToggleTheme,
  ])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return actions.slice(0, 18)
    return actions
      .filter(
        (a) =>
          a.title.toLowerCase().includes(q) ||
          a.group.toLowerCase().includes(q) ||
          (a.subtitle?.toLowerCase().includes(q) ?? false),
      )
      .slice(0, 20)
  }, [actions, query])

  useEffect(() => {
    setCursor(0)
  }, [query])

  useEffect(() => {
    if (open) document.getElementById('command-' + cursor)?.scrollIntoView({ block: 'nearest' })
  }, [cursor, open])
  if (!open) return null

  return (
    <div
      aria-modal="true"
      role="dialog"
      className="fixed inset-0 z-[70] flex items-start justify-center bg-black/50 pt-[12vh] backdrop-blur-[3px]"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose()
      }}
    >
      <div
        className="animate-modal-in flex w-[540px] max-w-[calc(100vw-32px)] flex-col overflow-hidden rounded-2xl border"
        style={{
          background: 'var(--bg-elevated)',
          borderColor: 'var(--border-strong)',
          boxShadow: 'var(--shadow-float)',
        }}
      >
        <div
          className="flex items-center gap-2.5 border-b px-4 py-3"
          style={{ borderColor: 'var(--border)' }}
        >
          <Search className="h-4 w-4 shrink-0" style={{ color: 'var(--text-muted)' }} />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.nativeEvent.isComposing) return
              if (e.key === 'Escape') {
                onClose()
              } else if (e.key === 'ArrowDown') {
                e.preventDefault()
                setCursor((c) => (filtered.length ? (c + 1) % filtered.length : 0))
              } else if (e.key === 'ArrowUp') {
                e.preventDefault()
                setCursor((c) =>
                  filtered.length ? (c - 1 + filtered.length) % filtered.length : 0,
                )
              } else if (e.key === 'Enter' && filtered[cursor]) {
                e.preventDefault()
                filtered[cursor].run()
              }
            }}
            placeholder="搜索角色、切换当前 MOD、跳转游戏或执行命令…"
            className="w-full bg-transparent text-[13.5px] outline-none"
            style={{ color: 'var(--text)' }}
          />
          <kbd className="kbd-cap text-[10px]">Esc</kbd>
        </div>

        <div className="max-h-[360px] overflow-y-auto p-1.5">
          {filtered.length === 0 ? (
            <div className="py-10 text-center text-[12.5px]" style={{ color: 'var(--text-muted)' }}>
              没有匹配结果
            </div>
          ) : (
            filtered.map((item, idx) => {
              const Icon = item.icon
              const active = idx === cursor
              return (
                <button
                  key={item.id}
                  id={'command-' + idx}
                  onMouseEnter={() => setCursor(idx)}
                  onClick={() => item.run()}
                  className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left transition-colors"
                  style={{
                    background: active ? 'var(--bg-subtle-hover)' : 'transparent',
                  }}
                >
                  <Icon
                    className="h-4 w-4 shrink-0"
                    style={{ color: active ? 'var(--text)' : 'var(--text-muted)' }}
                  />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-[13px] font-medium">{item.title}</div>
                    {item.subtitle && (
                      <div className="truncate text-[11px]" style={{ color: 'var(--text-muted)' }}>
                        {item.subtitle}
                      </div>
                    )}
                  </div>
                  {item.badge && (
                    <span
                      className="rounded-full px-2 py-0.5 text-[10.5px] font-medium"
                      style={{
                        background:
                          item.badge === '已启用' ? 'var(--status-on-bg)' : 'var(--bg-subtle)',
                        color: item.badge === '已启用' ? 'var(--status-on)' : 'var(--text-dim)',
                      }}
                    >
                      {item.badge}
                    </span>
                  )}
                  <span className="text-[10.5px]" style={{ color: 'var(--text-muted)' }}>
                    {item.group}
                  </span>
                </button>
              )
            })
          )}
        </div>
      </div>
    </div>
  )
}
