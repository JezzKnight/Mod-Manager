import { useCallback, useEffect, useMemo, useState, useRef, useEffectEvent } from 'react'
import { getCurrentWebview } from '@tauri-apps/api/webview'
import { api } from './api'
import { CommandPalette } from './components/CommandPalette'
import { LightboxModal } from './components/LightboxModal'
import { useLibrary } from './useLibrary'
import { PreviewImportModal } from './components/PreviewImportModal'
import { TitleBar } from './components/TitleBar'
import { ToastContainer } from './components/ToastContainer'
import { CharactersPage } from './pages/CharactersPage'
import { LibraryPage } from './pages/LibraryPage'
import { RepositoryPage } from './pages/RepositoryPage'
import { SettingsPage } from './pages/SettingsPage'
import type {
  AutoRefreshConfig,
  CardAspect,
  GameInfo,
  LayoutMode,
  ModEntry,
  NavTab,
  ToastItem,
  UiPrefs,
} from './types'

const ARCHIVE_RE = /\.(zip|7z|rar)$/i

export function App() {
  const [tab, setTab] = useState<NavTab>('library')
  const [games, setGames] = useState<GameInfo[]>([])
  const [activeGame, setActiveGame] = useState('')
  const [repoFolder, setRepoFolder] = useState('')
  const [autoRefresh, setAutoRefresh] = useState<AutoRefreshConfig>({
    enabled: true,
    onFocus: true,
    immediate: false,
    hotkeyVk: 0x79,
  })
  const [uiPrefs, setUiPrefs] = useState<UiPrefs>({
    theme: 'dark',
    layout: 'grid',
    cardAspect: 'portrait',
  })

  const [startupError, setStartupError] = useState('')
  const bootId = useRef(0)
  const [pinned, setPinned] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [previewMod, setPreviewMod] = useState<ModEntry | null>(null)
  const [lightbox, setLightbox] = useState<{ src: string; title: string } | null>(null)
  const [isDraggingArchive, setIsDraggingArchive] = useState(false)
  const [toasts, setToasts] = useState<ToastItem[]>([])

  const toast = useCallback((type: ToastItem['type'], title: string, message?: string) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
    setToasts((prev) => [...prev.slice(-3), { id, type, title, message }])
    setTimeout(
      () => {
        setToasts((prev) => prev.filter((t) => t.id !== id))
      },
      type === 'error' ? 7600 : 3600,
    )
  }, [])

  const activeGameObj = useMemo(
    () => games.find((g) => g.name === activeGame) ?? null,
    [games, activeGame],
  )

  // Apply the saved theme
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', uiPrefs.theme)
  }, [uiPrefs.theme])

  const library = useLibrary(activeGame, activeGameObj?.folder ?? '', toast)
  const {
    characters,
    selectedCharacter,
    mods,
    loadingChars,
    loadingMods,
    importProgress,
    setImportProgress,
    selectCharacter: handleSelectCharacter,
    toggleMod: handleToggleMod,
    deleteMod: handleDeleteMod,
    refresh,
  } = library
  const reportError = useCallback(
    (err: unknown) => toast('error', '操作失败', String(err)),
    [toast],
  )

  const reloadBootstrap = useCallback(async () => {
    const id = ++bootId.current
    try {
      const boot = await api.bootstrap()
      if (id !== bootId.current) return
      setGames(boot.games)
      setActiveGame(boot.activeGame)
      setRepoFolder(boot.repoFolder)
      setAutoRefresh(boot.autoRefresh)
      setUiPrefs(boot.uiPrefs)
      setStartupError('')
    } catch (e) {
      if (id === bootId.current) setStartupError(String(e))
    }
  }, [])
  useEffect(() => {
    reloadBootstrap()
  }, [reloadBootstrap])

  // Surface errors from native dialogs and shell actions.
  useEffect(() => {
    const handler = (e: PromiseRejectionEvent) => {
      e.preventDefault()
      reportError(e.reason)
    }
    window.addEventListener('unhandledrejection', handler)
    return () => window.removeEventListener('unhandledrejection', handler)
  }, [reportError])

  // Background event listeners (3DMigoto refresh + archive import progress)
  useEffect(() => {
    const unlistenRefresh = api.onRefreshSent(() => {
      toast('info', '已触发游戏重载', '已向游戏窗口发送刷新快捷键')
    })
    const unlistenImport = api.onImportProgress((p) => {
      setImportProgress((prev) => (prev ? p : null))
    })
    return () => {
      unlistenRefresh.then((fn) => fn())
      unlistenImport.then((fn) => fn())
    }
  }, [toast])

  // Global keyboard shortcuts (Ctrl+K command palette, F5 refresh)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (
        e.defaultPrevented ||
        previewMod ||
        lightbox ||
        document.querySelector('dialog[open], [aria-modal=true],.drawer')
      )
        return
      if (e.ctrlKey && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((v) => !v)
      } else if (e.key === 'F5') {
        e.preventDefault()
        refresh()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [refresh, previewMod, lightbox])

  const handleDrop = useEffectEvent((paths: string[] | null) => {
    setIsDraggingArchive(false)
    if (
      tab !== 'library' ||
      previewMod ||
      paletteOpen ||
      lightbox ||
      document.querySelector('dialog[open],.drawer')
    )
      return
    if (paths === null) {
      setIsDraggingArchive(!!selectedCharacter)
      return
    }
    const archives = paths.filter((p) => ARCHIVE_RE.test(p))
    if (archives.length) library.install(archives)
  })
  useEffect(() => {
    const unlisten = getCurrentWebview().onDragDropEvent(({ payload }) => {
      if (payload.type === 'enter') handleDrop(null)
      if (payload.type === 'leave') handleDrop([])
      if (payload.type === 'drop') handleDrop(payload.paths)
    })
    return () => {
      unlisten.then((fn) => fn())
    }
  }, [])

  function handleSelectGame(game: string) {
    if (game === activeGame) return
    bootId.current++
    library.reset()
    setActiveGame(game)
    api.setActiveGame(game).catch(reportError)
  }

  async function handleAddModFiles() {
    const paths = await api.pickArchives()
    await library.install(paths)
  }

  async function handleTriggerRefresh() {
    if (!activeGame) return
    setRefreshing(true)
    try {
      await api.triggerRefreshNow(activeGame)
      toast('success', '已发送重载键', `已通知「${activeGame}」重载 MOD`)
    } catch (err) {
      toast('error', '无法发送刷新键', String(err))
    } finally {
      setRefreshing(false)
    }
  }

  async function handleTogglePin() {
    const next = !pinned
    try {
      await api.setAlwaysOnTop(next)
      setPinned(next)
    } catch (err) {
      toast('error', '置顶切换失败', String(err))
    }
  }

  function persistPrefs(next: UiPrefs) {
    setUiPrefs(next)
    api.setUiPrefs(next).catch(reportError)
  }

  return (
    <div className="flex h-full flex-col overflow-hidden" style={{ background: 'var(--bg-app)' }}>
      <TitleBar
        tab={tab}
        onNavigate={setTab}
        theme={uiPrefs.theme}
        pinned={pinned}
        refreshing={refreshing}
        onToggleTheme={() =>
          persistPrefs({
            ...uiPrefs,
            theme: uiPrefs.theme === 'dark' ? 'light' : 'dark',
          })
        }
        onTogglePin={handleTogglePin}
        onTriggerRefresh={handleTriggerRefresh}
        onOpenPalette={() => setPaletteOpen(true)}
      />

      <div className="flex min-h-0 flex-1 overflow-hidden">
        {startupError && (
          <div className="startup-error">
            <div className="empty">
              <h2>无法载入配置</h2>
              <p>{startupError}</p>
              <button className="control" onClick={reloadBootstrap}>
                重试
              </button>
            </div>
          </div>
        )}

        {tab === 'library' && (
          <LibraryPage
            onNavigate={setTab}
            games={games}
            activeGame={activeGame}
            characters={characters}
            selectedCharacter={selectedCharacter}
            mods={mods}
            loadingChars={loadingChars}
            loadingMods={loadingMods}
            layout={uiPrefs.layout}
            cardAspect={uiPrefs.cardAspect}
            isDraggingArchive={isDraggingArchive}
            importProgress={importProgress}
            onSelectGame={handleSelectGame}
            onSelectCharacter={handleSelectCharacter}
            onToggleMod={handleToggleMod}
            onDeleteMod={handleDeleteMod}
            onOpenImportPreview={(m) => setPreviewMod(m)}
            onOpenLightbox={(src, title) => setLightbox({ src, title })}
            onAddModFiles={handleAddModFiles}
            onRefresh={() => refresh()}
            onChangeLayout={(layout: LayoutMode) => persistPrefs({ ...uiPrefs, layout })}
            onChangeAspect={(cardAspect: CardAspect) => persistPrefs({ ...uiPrefs, cardAspect })}
            onToast={toast}
          />
        )}

        {tab === 'characters' && (
          <CharactersPage
            key={activeGame}
            onSelectGame={handleSelectGame}
            games={games}
            activeGame={activeGame}
            onChanged={refresh}
            onToast={toast}
          />
        )}

        {tab === 'repository' && (
          <RepositoryPage
            games={games}
            repoFolder={repoFolder}
            onChanged={() => refresh()}
            onOpenSettings={() => setTab('settings')}
            onToast={toast}
          />
        )}

        {tab === 'settings' && (
          <SettingsPage
            games={games}
            repoFolder={repoFolder}
            autoRefresh={autoRefresh}
            uiPrefs={uiPrefs}
            onUpdateGameFolder={async (game, folder) => {
              await api.setGameFolder(game, folder)
              library.reset()
              await reloadBootstrap()
              refresh()
              toast('success', '游戏目录已保存', `${game} → ${folder}`)
            }}
            onToggleGameEnabled={async (game, enabled) => {
              await api.setGameEnabled(game, enabled)
              library.reset()
              await reloadBootstrap()
              refresh()
            }}
            onUpdateRepoFolder={async (folder) => {
              await api.setRepoFolder(folder)
              setRepoFolder(folder)
              toast('success', '仓库目录已保存', folder)
            }}
            onUpdateAutoRefresh={async (next) => {
              await api.setAutoRefresh(next)
              setAutoRefresh(next)
            }}
            onUpdateUiPrefs={persistPrefs}
          />
        )}
      </div>

      <PreviewImportModal
        open={Boolean(previewMod)}
        game={activeGame}
        character={selectedCharacter}
        mod={previewMod}
        onClose={() => setPreviewMod(null)}
        onSaved={(updated) => {
          refresh()
          toast('success', '预览图已更新', updated.displayName)
        }}
        onError={(msg) => toast('error', '导入预览图失败', msg)}
      />

      <LightboxModal
        open={Boolean(lightbox)}
        src={lightbox?.src ?? null}
        title={lightbox?.title ?? ''}
        onClose={() => setLightbox(null)}
      />

      <CommandPalette
        open={paletteOpen}
        games={games}
        characters={characters}
        mods={mods}
        activeGame={activeGame}
        theme={uiPrefs.theme}
        onClose={() => setPaletteOpen(false)}
        onSelectGame={handleSelectGame}
        onSelectCharacter={handleSelectCharacter}
        onToggleMod={handleToggleMod}
        onNavigate={setTab}
        onToggleTheme={() =>
          persistPrefs({
            ...uiPrefs,
            theme: uiPrefs.theme === 'dark' ? 'light' : 'dark',
          })
        }
        onTriggerRefresh={handleTriggerRefresh}
      />

      <ToastContainer
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  )
}
