import { getCurrentWindow } from '@tauri-apps/api/window'
import { isTauri } from '@tauri-apps/api/core'
import { Minus, Moon, Pin, RefreshCw, Search, Square, Sun, X } from 'lucide-react'
import { Navigation } from './Navigation'
import type { NavTab, ThemeMode } from '../types'

interface Props {
  tab: NavTab
  onNavigate: (tab: NavTab) => void
  theme: ThemeMode
  pinned: boolean
  refreshing: boolean
  onToggleTheme: () => void
  onTogglePin: () => void
  onTriggerRefresh: () => void
  onOpenPalette: () => void
}

export function TitleBar(p: Props) {
  const win = isTauri() ? getCurrentWindow() : null
  return (
    <header className="title-bar" data-tauri-drag-region>
      <div data-tauri-drag-region className="brand">
        <svg viewBox="0 0 36 30" width="33" aria-hidden="true" fill="currentColor">
          <path d="M0 26 9 4h6l3 10 8-10h8l-8 22h-7l4.8-12.3-7.3 8.9h-2.4L11 14 6.6 26Z" />
          <path d="M28.5 26 31 20h5l-2.5 6Z" opacity=".55" />
        </svg>
        MOD Manager
      </div>
      <Navigation active={p.tab} onChange={p.onNavigate} />
      <div className="flex-1 self-stretch" data-tauri-drag-region />
      <button className="quick" title="快速搜索和命令" onClick={p.onOpenPalette}>
        <Search size={15} />
        <span>快速搜索</span>
        <kbd>Ctrl K</kbd>
      </button>
      {win && (
        <button
          className="icon"
          disabled={p.refreshing}
          title="重载游戏模组"
          onClick={p.onTriggerRefresh}
        >
          <RefreshCw size={16} className={p.refreshing ? 'animate-spin' : ''} />
        </button>
      )}
      <button
        className="icon"
        title={p.theme === 'dark' ? '切换浅色模式' : '切换深色模式'}
        onClick={p.onToggleTheme}
      >
        {p.theme === 'dark' ? <Sun size={17} /> : <Moon size={16} />}
      </button>
      {win ? (
        <>
          <button className="icon" title="窗口置顶" aria-pressed={p.pinned} onClick={p.onTogglePin}>
            <Pin size={16} />
          </button>
          <i className="divider" />
          <button className="icon" aria-label="最小化" onClick={() => win.minimize()}>
            <Minus size={15} />
          </button>
          <button className="icon" aria-label="最大化" onClick={() => win.toggleMaximize()}>
            <Square size={13} />
          </button>
          <button className="icon close" aria-label="关闭" onClick={() => win.close()}>
            <X size={17} />
          </button>
        </>
      ) : (
        <span className="demo">浏览器预览</span>
      )}
    </header>
  )
}
