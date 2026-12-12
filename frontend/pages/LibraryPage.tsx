import { useEffect, useRef, useState } from 'react'
import {
  Check,
  CircleCheck,
  FolderOpen,
  Grid2x2,
  ImagePlus,
  Keyboard,
  List,
  PackageOpen,
  Plus,
  RefreshCw,
  Search,
  Maximize2,
  SlidersHorizontal,
  Trash2,
  UploadCloud,
  UsersRound,
  X,
} from 'lucide-react'
import { api } from '../api'
import { CharacterSidebar } from '../components/CharacterSidebar'
import { ConfirmDelete } from '../components/ConfirmDelete'
import { ModCard } from '../components/ModCard'
import { ShortcutPanel } from '../components/ShortcutPanel'
import type {
  CardAspect,
  CharacterInfo,
  GameInfo,
  LayoutMode,
  ModEntry,
  NavTab,
  ToastItem,
} from '../types'

interface Props {
  games: GameInfo[]
  activeGame: string
  characters: CharacterInfo[]
  selectedCharacter: string
  mods: ModEntry[]
  loadingChars: boolean
  loadingMods: boolean
  layout: LayoutMode
  cardAspect: CardAspect
  isDraggingArchive: boolean
  importProgress: { current: number; total: number; name: string } | null
  onNavigate: (tab: NavTab) => void
  onSelectGame: (game: string) => void
  onSelectCharacter: (name: string) => void
  onToggleMod: (mod: ModEntry, exclusive?: boolean) => void
  onDeleteMod: (mod: ModEntry) => void
  onOpenImportPreview: (mod: ModEntry) => void
  onOpenLightbox: (src: string, title: string) => void
  onAddModFiles: () => void
  onRefresh: () => void
  onChangeLayout: (layout: LayoutMode) => void
  onChangeAspect: (aspect: CardAspect) => void
  onToast: (type: ToastItem['type'], title: string, message?: string) => void
}

const aspects = { portrait: '4:5', square: '1:1', landscape: '16:10' }
const filters = ['全部', '已启用', '已禁用'] as const

export function LibraryPage(p: Props) {
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<(typeof filters)[number]>('全部')
  const [options, setOptions] = useState(false)
  const [menu, setMenu] = useState<{ x: number; y: number; mod: ModEntry } | null>(null)
  const [removing, setRemoving] = useState<ModEntry | null>(null)
  const [inspecting, setInspecting] = useState<ModEntry | null>(null)
  const search = useRef<HTMLInputElement>(null)
  const current = p.characters.find((c) => c.name === p.selectedCharacter)
  const game = p.games.find((g) => g.name === p.activeGame)
  const configured = !!game?.folder
  const active = p.mods.filter((m) => !m.disabled).length
  const filtered = p.mods.filter(
    (m) =>
      (filter === '全部' || m.disabled === (filter === '已禁用')) &&
      m.displayName.toLowerCase().includes(query.trim().toLowerCase()),
  )

  useEffect(() => {
    setQuery('')
    setFilter('全部')
    setInspecting(null)
    setMenu(null)
    setRemoving(null)
  }, [p.selectedCharacter, p.activeGame])
  useEffect(() => {
    const close = () => {
      setOptions(false)
      setMenu(null)
    }
    const key = (e: KeyboardEvent) => {
      if (e.defaultPrevented || document.querySelector('dialog[open], [aria-modal="true"]')) return
      if (e.key === 'Escape') {
        close()
        setInspecting(null)
      }
      if (
        (e.ctrlKey && e.key === 'f') ||
        (e.key === '/' && !(e.target instanceof HTMLInputElement))
      ) {
        e.preventDefault()
        search.current?.focus()
      }
    }
    window.addEventListener('keydown', key)
    window.addEventListener('click', close)
    return () => {
      window.removeEventListener('keydown', key)
      window.removeEventListener('click', close)
    }
  }, [])
  const openDir = (path: string) =>
    api.openFolder(path).catch((e) => p.onToast('error', '无法打开目录', String(e)))
  const manage = () => p.onNavigate('characters')
  const empty = !current || !p.mods.length
  const isLoading = p.loadingChars || p.loadingMods

  return (
    <div className="library">
      <CharacterSidebar key={p.activeGame} {...p} onManage={manage} />
      <main className="workspace">
        <div className="library-heading">
          <div className="min-w-0 flex-1">
            <h1 title={current?.name}>{current?.name || '模组库'}</h1>
            <div className="summary">
              {current ? (
                <>
                  共 {p.mods.length} 个模组 <i /> 已启用 {active} 个
                </>
              ) : (
                p.activeGame
              )}
            </div>
          </div>
          {current && (
            <>
              <button className="icon" onClick={() => openDir(current.path)} title="打开角色目录">
                <FolderOpen size={18} />
              </button>
              <button className="icon" onClick={p.onRefresh} title="重新扫描 (F5)">
                <RefreshCw size={16} className={isLoading ? 'animate-spin' : ''} />
              </button>
              <button
                className="control primary ml-2"
                onClick={p.onAddModFiles}
                disabled={!!p.importProgress}
              >
                <Plus size={17} />
                导入模组
              </button>
            </>
          )}
        </div>
        {current && !empty && (
          <div className="toolbar">
            <div className="filters">
              {filters.map((f) => (
                <button aria-pressed={filter === f} key={f} onClick={() => setFilter(f)}>
                  {f}
                </button>
              ))}
            </div>
            <label className="search-box ml-auto">
              <Search size={15} />
              <input
                ref={search}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="搜索模组"
                aria-label="搜索模组"
              />
              {query ? (
                <button title="清除搜索" onClick={() => setQuery('')}>
                  <X size={14} />
                </button>
              ) : (
                <kbd>/</kbd>
              )}
            </label>
            <div className="layouts">
              <button
                aria-pressed={p.layout === 'grid'}
                title="网格视图"
                onClick={() => p.onChangeLayout('grid')}
              >
                <Grid2x2 size={16} />
              </button>
              <button
                aria-pressed={p.layout === 'list'}
                title="列表视图"
                onClick={() => p.onChangeLayout('list')}
              >
                <List size={18} />
              </button>
            </div>
            {p.layout === 'grid' && (
              <div className="relative">
                <button
                  className="icon"
                  aria-expanded={options}
                  title="预览比例"
                  onClick={(e) => {
                    e.stopPropagation()
                    setMenu(null)
                    setOptions(!options)
                  }}
                >
                  <SlidersHorizontal size={16} />
                </button>
                {options && (
                  <div className="popover view-menu">
                    <small>预览比例</small>
                    {(Object.keys(aspects) as CardAspect[]).map((a) => (
                      <button key={a} onClick={() => p.onChangeAspect(a)}>
                        {aspects[a]}
                        {p.cardAspect === a && <Check size={15} className="ml-auto" />}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
        <div className="gallery-scroll" key={p.selectedCharacter} onScroll={() => setMenu(null)}>
          {isLoading && empty ? (
            <div className="empty">
              <RefreshCw className="animate-spin" />
              正在读取模组…
            </div>
          ) : empty ? (
            <div className="empty">
              <div className="empty-art">
                {!configured ? <FolderOpen /> : !current ? <UsersRound /> : <PackageOpen />}
              </div>
              <h2>{!configured ? '选择模组主目录' : !current ? '暂无可见角色' : '还没有模组'}</h2>
              <p>
                {!configured
                  ? '选择包含各个角色文件夹的目录，游戏之间的设置相互独立。'
                  : !current
                    ? '请检查目录是否可用，或在角色管理中新建、显示角色。'
                    : '将 ZIP、7Z 或 RAR 压缩包拖到这里，安装到当前角色。'}
              </p>
              <button
                className="control primary"
                onClick={
                  !configured ? () => p.onNavigate('settings') : !current ? manage : p.onAddModFiles
                }
              >
                {!configured ? '前往设置' : !current ? '管理角色' : '选择压缩包'}
              </button>
            </div>
          ) : !filtered.length ? (
            <div className="empty">
              <Search />
              <h2>没有匹配的模组</h2>
              <button
                className="control"
                onClick={() => {
                  setFilter('全部')
                  setQuery('')
                }}
              >
                清除筛选
              </button>
            </div>
          ) : (
            <div className={'gallery ' + p.layout + '-view ' + p.cardAspect}>
              {filtered.map((m) => (
                <ModCard
                  key={m.path + m.previewUrl}
                  mod={m}
                  onToggle={() => p.onToggleMod(m)}
                  onPreview={(available) =>
                    available && m.previewFullUrl
                      ? p.onOpenLightbox(m.previewFullUrl, m.displayName)
                      : p.onOpenImportPreview(m)
                  }
                  onInspect={() => setInspecting(m)}
                  onMenu={(x, y) => {
                    setOptions(false)
                    setMenu({ x, y, mod: m })
                  }}
                />
              ))}
            </div>
          )}
        </div>
        {p.importProgress && (
          <div className="progress truncate">
            导入中 {p.importProgress.current} / {p.importProgress.total}　{p.importProgress.name}
          </div>
        )}
      </main>
      {p.isDraggingArchive && (
        <div className="drop-overlay">
          <UploadCloud size={40} />
          松开以导入到「{p.selectedCharacter}」
        </div>
      )}
      {menu && (
        <div
          className="popover mod-menu"
          style={{
            left: Math.max(6, Math.min(menu.x, innerWidth - 196)),
            top: Math.min(menu.y, innerHeight - 302),
          }}
        >
          <button onClick={() => p.onToggleMod(menu.mod)}>
            <Check />
            {menu.mod.disabled ? '启用此项' : '禁用此项'}
          </button>
          <button onClick={() => p.onToggleMod(menu.mod, true)}>
            <CircleCheck />
            仅启用此项
          </button>
          {menu.mod.previewFullUrl && (
            <button
              onClick={() => p.onOpenLightbox(menu.mod.previewFullUrl!, menu.mod.displayName)}
            >
              <Maximize2 />
              查看原图
            </button>
          )}
          <button onClick={() => setInspecting(menu.mod)}>
            <Keyboard />
            查看快捷键
          </button>
          <button onClick={() => p.onOpenImportPreview(menu.mod)}>
            <ImagePlus />
            更换预览图
          </button>
          <button onClick={() => openDir(menu.mod.path)}>
            <FolderOpen />
            打开模组目录
          </button>
          <hr />
          <button className="text-[var(--danger)]" onClick={() => setRemoving(menu.mod)}>
            <Trash2 />
            删除模组
          </button>
        </div>
      )}
      {removing && (
        <ConfirmDelete
          title="删除模组？"
          detail={'将永久删除「' + removing.displayName + '」的文件夹和全部内容。'}
          onClose={() => setRemoving(null)}
          onConfirm={() => p.onDeleteMod(removing)}
        />
      )}
      {inspecting && (
        <div
          className="drawer"
          onMouseDown={(e) => {
            if (e.currentTarget === e.target) setInspecting(null)
          }}
        >
          <ShortcutPanel
            targetMod={inspecting}
            onClose={() => setInspecting(null)}
            onToast={p.onToast}
          />
        </div>
      )}
    </div>
  )
}
