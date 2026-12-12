import { FolderOpen, FolderSearch, RefreshCw } from 'lucide-react'
import { api } from '../api'
import type {
  AutoRefreshConfig,
  CardAspect,
  GameInfo,
  LayoutMode,
  ThemeMode,
  UiPrefs,
} from '../types'

interface Props {
  games: GameInfo[]
  repoFolder: string
  autoRefresh: AutoRefreshConfig
  uiPrefs: UiPrefs
  onUpdateGameFolder: (game: string, folder: string) => void
  onToggleGameEnabled: (game: string, enabled: boolean) => void
  onUpdateRepoFolder: (folder: string) => void
  onUpdateAutoRefresh: (next: AutoRefreshConfig) => void
  onUpdateUiPrefs: (next: UiPrefs) => void
}

const HOTKEY_OPTIONS = [
  { label: 'F10 (默认)', vk: 0x79 },
  { label: 'F9', vk: 0x78 },
  { label: 'F8', vk: 0x77 },
  { label: 'F11', vk: 0x7a },
  { label: 'F12', vk: 0x7b },
  { label: 'Insert', vk: 0x2d },
  { label: 'Home', vk: 0x24 },
]

function Toggle({
  checked,
  disabled,
  label,
  onChange,
}: {
  checked: boolean
  disabled?: boolean
  label: string
  onChange: (next: boolean) => void
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-label={label}
      aria-checked={checked}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className="relative h-5 w-9 shrink-0 rounded-full transition-colors disabled:opacity-40"
      style={{
        background: checked ? 'var(--status-on)' : 'var(--bg-subtle-hover)',
      }}
    >
      <span
        className={`absolute left-[2px] top-[2px] h-4 w-4 rounded-full bg-white shadow transition-transform ${
          checked ? 'translate-x-4' : 'translate-x-0'
        }`}
      />
    </button>
  )
}

export function SettingsPage({
  games,
  repoFolder,
  autoRefresh,
  uiPrefs,
  onUpdateGameFolder,
  onToggleGameEnabled,
  onUpdateRepoFolder,
  onUpdateAutoRefresh,
  onUpdateUiPrefs,
}: Props) {
  async function pickGameFolder(g: GameInfo) {
    const picked = await api.pickFolder(`选择「${g.name}」的模组主目录`, g.folder)
    if (picked) onUpdateGameFolder(g.name, picked)
  }

  async function pickRepo() {
    const picked = await api.pickFolder('选择 MOD 仓库文件夹', repoFolder)
    if (picked) onUpdateRepoFolder(picked)
  }

  return (
    <div className="min-w-0 flex-1 overflow-y-auto px-8 py-6">
      <div className="mx-auto max-w-[760px] space-y-7 pb-10">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">设置</h1>
          <p className="mt-1 text-[12.5px]" style={{ color: 'var(--text-muted)' }}>
            模组主目录下的每个文件夹对应一个角色，角色文件夹内存放各个模组。
          </p>
        </div>

        {/* Games & Paths */}
        <section className="space-y-2.5">
          <h2
            className="text-[11.5px] font-semibold uppercase tracking-wider"
            style={{ color: 'var(--text-muted)' }}
          >
            游戏管理与目录
          </h2>
          <div
            className="divide-y overflow-hidden rounded-2xl border"
            style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
          >
            {games.map((g) => (
              <div
                key={g.name}
                className="flex flex-col gap-2.5 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between"
                style={{ borderColor: 'var(--border-subtle)' }}
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full" style={{ background: g.accent }} />
                    <span className="text-[13.5px] font-medium">{g.name}</span>
                  </div>
                  <div
                    className="mt-0.5 truncate font-mono text-[11.5px]"
                    style={{ color: g.folder ? 'var(--text-dim)' : 'var(--text-muted)' }}
                    title={g.folder}
                  >
                    {g.folder || '未设置主目录'}
                  </div>
                </div>

                <div className="flex items-center gap-2.5">
                  {g.folder && (
                    <button
                      onClick={() => api.openFolder(g.folder)}
                      title="打开目录"
                      className="rounded-lg border p-1.5 hover:bg-[var(--bg-subtle-hover)]"
                      style={{ borderColor: 'var(--border)', color: 'var(--text-dim)' }}
                    >
                      <FolderOpen className="h-3.5 w-3.5" />
                    </button>
                  )}
                  <button
                    onClick={() => pickGameFolder(g)}
                    className="flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-[12px] font-medium hover:bg-[var(--bg-subtle-hover)]"
                    style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
                  >
                    <FolderSearch className="h-3.5 w-3.5" />
                    <span>选择目录</span>
                  </button>
                  <Toggle
                    label={g.name}
                    checked={g.enabled}
                    disabled={g.enabled && games.filter((x) => x.enabled).length === 1}
                    onChange={(next) => onToggleGameEnabled(g.name, next)}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Repository */}
        <section className="space-y-2.5">
          <h2
            className="text-[11.5px] font-semibold uppercase tracking-wider"
            style={{ color: 'var(--text-muted)' }}
          >
            仓库路径
          </h2>
          <div
            className="flex items-center justify-between gap-4 rounded-2xl border px-4 py-3.5"
            style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
          >
            <div className="min-w-0 flex-1">
              <div className="text-[13.5px] font-medium">MOD 压缩包仓库</div>
              <div
                className="mt-0.5 truncate font-mono text-[11.5px]"
                style={{ color: repoFolder ? 'var(--text-dim)' : 'var(--text-muted)' }}
              >
                {repoFolder || '未设置'}
              </div>
            </div>
            <button
              onClick={pickRepo}
              className="flex shrink-0 items-center gap-1.5 rounded-lg border px-3 py-1.5 text-[12px] font-medium hover:bg-[var(--bg-subtle-hover)]"
              style={{ borderColor: 'var(--border)' }}
            >
              <FolderSearch className="h-3.5 w-3.5" />
              <span>选择目录</span>
            </button>
          </div>
        </section>

        {/* Auto Refresh */}
        <section className="space-y-2.5">
          <h2
            className="text-[11.5px] font-semibold uppercase tracking-wider"
            style={{ color: 'var(--text-muted)' }}
          >
            3DMigoto 自动刷新
          </h2>
          <div
            className="divide-y overflow-hidden rounded-2xl border"
            style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
          >
            <div
              className="flex items-center justify-between gap-4 px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <div>
                <div className="text-[13.5px] font-medium">切换 MOD 后自动重载</div>
                <div className="mt-0.5 text-[12px]" style={{ color: 'var(--text-muted)' }}>
                  通过重载快捷键通知 3DMigoto 重新扫描模组目录
                </div>
              </div>
              <Toggle
                label="自动重载"
                checked={autoRefresh.enabled}
                onChange={(enabled) =>
                  onUpdateAutoRefresh({
                    ...autoRefresh,
                    enabled,
                    onFocus: autoRefresh.onFocus || !autoRefresh.immediate,
                  })
                }
              />
            </div>

            <div
              className="flex items-center justify-between gap-4 px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <div>
                <div className="text-[13.5px] font-medium">切回游戏时补发（推荐）</div>
                <div className="mt-0.5 text-[12px]" style={{ color: 'var(--text-muted)' }}>
                  仅在对应游戏窗口位于前台时发送重载键
                </div>
              </div>
              <Toggle
                label="切回时重载"
                checked={autoRefresh.onFocus}
                disabled={!autoRefresh.enabled}
                onChange={(onFocus) =>
                  onUpdateAutoRefresh({
                    ...autoRefresh,
                    onFocus,
                    enabled: onFocus || autoRefresh.immediate,
                  })
                }
              />
            </div>

            <div
              className="flex items-center justify-between gap-4 px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <div>
                <div className="text-[13.5px] font-medium">立即激活游戏窗口刷新</div>
                <div className="mt-0.5 text-[12px]" style={{ color: 'var(--text-muted)' }}>
                  切换 MOD 后立刻切到游戏发键再切回（适合置顶窗口或手柄游玩）
                </div>
              </div>
              <Toggle
                label="立即刷新"
                checked={autoRefresh.immediate}
                disabled={!autoRefresh.enabled}
                onChange={(immediate) =>
                  onUpdateAutoRefresh({
                    ...autoRefresh,
                    immediate,
                    onFocus: !immediate || autoRefresh.onFocus,
                  })
                }
              />
            </div>

            <div
              className="flex items-center justify-between gap-4 px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <div className="flex items-center gap-2">
                <RefreshCw className="h-4 w-4" style={{ color: 'var(--text-dim)' }} />
                <div>
                  <div className="text-[13.5px] font-medium">重载快捷键</div>
                  <div className="mt-0.5 text-[12px]" style={{ color: 'var(--text-muted)' }}>
                    需与 XXMI / d3dx.ini 中的 reload_config 一致
                  </div>
                </div>
              </div>
              <select
                value={autoRefresh.hotkeyVk}
                onChange={(e) =>
                  onUpdateAutoRefresh({ ...autoRefresh, hotkeyVk: Number(e.target.value) })
                }
                className="rounded-lg border px-2.5 py-1.5 text-[12.5px] outline-none"
                style={{
                  background: 'var(--bg-input)',
                  borderColor: 'var(--border)',
                  color: 'var(--text)',
                }}
              >
                {HOTKEY_OPTIONS.map((opt) => (
                  <option key={opt.vk} value={opt.vk}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </section>

        {/* Appearance */}
        <section className="space-y-2.5">
          <h2
            className="text-[11.5px] font-semibold uppercase tracking-wider"
            style={{ color: 'var(--text-muted)' }}
          >
            外观与视图偏好
          </h2>
          <div
            className="divide-y overflow-hidden rounded-2xl border"
            style={{ background: 'var(--bg-panel)', borderColor: 'var(--border)' }}
          >
            <div
              className="flex items-center justify-between px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <span className="text-[13.5px] font-medium">主题风格</span>
              <div
                className="flex gap-1 rounded-xl border p-1"
                style={{ borderColor: 'var(--border)', background: 'var(--bg-input)' }}
              >
                {(['dark', 'light'] as ThemeMode[]).map((t) => (
                  <button
                    key={t}
                    onClick={() => onUpdateUiPrefs({ ...uiPrefs, theme: t })}
                    className="rounded-lg px-3 py-1 text-[12px] font-medium"
                    style={{
                      background: uiPrefs.theme === t ? 'var(--accent-solid)' : 'transparent',
                      color: uiPrefs.theme === t ? 'var(--accent-solid-text)' : 'var(--text-dim)',
                    }}
                  >
                    {t === 'dark' ? '深色极简' : '浅色极简'}
                  </button>
                ))}
              </div>
            </div>

            <div
              className="flex items-center justify-between px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <span className="text-[13.5px] font-medium">默认视图</span>
              <div
                className="flex gap-1 rounded-xl border p-1"
                style={{ borderColor: 'var(--border)', background: 'var(--bg-input)' }}
              >
                {(['grid', 'list'] as LayoutMode[]).map((l) => (
                  <button
                    key={l}
                    onClick={() => onUpdateUiPrefs({ ...uiPrefs, layout: l })}
                    className="rounded-lg px-3 py-1 text-[12px] font-medium"
                    style={{
                      background: uiPrefs.layout === l ? 'var(--accent-solid)' : 'transparent',
                      color: uiPrefs.layout === l ? 'var(--accent-solid-text)' : 'var(--text-dim)',
                    }}
                  >
                    {l === 'grid' ? '画廊网格' : '紧凑列表'}
                  </button>
                ))}
              </div>
            </div>

            <div
              className="flex items-center justify-between px-4 py-3.5"
              style={{ borderColor: 'var(--border-subtle)' }}
            >
              <span className="text-[13.5px] font-medium">卡片预览比例</span>
              <div
                className="flex gap-1 rounded-xl border p-1"
                style={{ borderColor: 'var(--border)', background: 'var(--bg-input)' }}
              >
                {(['portrait', 'square', 'landscape'] as CardAspect[]).map((asp) => (
                  <button
                    key={asp}
                    onClick={() => onUpdateUiPrefs({ ...uiPrefs, cardAspect: asp })}
                    className="rounded-lg px-3 py-1 text-[12px] font-medium"
                    style={{
                      background:
                        uiPrefs.cardAspect === asp ? 'var(--accent-solid)' : 'transparent',
                      color:
                        uiPrefs.cardAspect === asp ? 'var(--accent-solid-text)' : 'var(--text-dim)',
                    }}
                  >
                    {asp === 'portrait' ? '4:5 肖像' : asp === 'square' ? '1:1 方形' : '16:10 宽屏'}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}
