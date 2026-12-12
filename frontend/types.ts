export type NavTab = 'library' | 'characters' | 'repository' | 'settings'
export type ThemeMode = 'dark' | 'light'
export type LayoutMode = 'grid' | 'list'
export type CardAspect = 'portrait' | 'square' | 'landscape'

export interface GameInfo {
  name: string
  iconDir: string
  accent: string
  folder: string
  enabled: boolean
  characterCount: number
}

export interface CharacterInfo {
  name: string
  path: string
  iconPath: string | null
  iconUrl: string | null
  modCount: number
  enabledCount: number
  hidden: boolean
}

export interface ModEntry {
  folderName: string
  path: string
  displayName: string
  disabled: boolean
  previewPath: string | null
  previewUrl: string | null
  previewFullUrl: string | null
  fromParent: boolean
}

export interface ShortcutEntry {
  label: string
  key: string
  iniPath: string
  sectionIndex: number
  sectionName: string
  rawKey: string
}

export interface AutoRefreshConfig {
  enabled: boolean
  onFocus: boolean
  immediate: boolean
  hotkeyVk: number
}

export interface UiPrefs {
  theme: ThemeMode
  layout: LayoutMode
  cardAspect: CardAspect
}

export interface BootstrapPayload {
  games: GameInfo[]
  activeGame: string
  repoFolder: string
  autoRefresh: AutoRefreshConfig
  uiPrefs: UiPrefs
  baseDir: string
}

export interface ImportResult {
  total: number
  created: number
  errors: string[]
}

export interface BatchOpResult {
  succeeded: string[]
  failed: string[]
}

export interface RepoItem {
  name: string
  path: string
  isDir: boolean
  isArchive: boolean
  size: number
  modifiedMs: number
}

export interface ToastItem {
  id: string
  type: 'success' | 'error' | 'info'
  title: string
  message?: string
}
