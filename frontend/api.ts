import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { open } from '@tauri-apps/plugin-dialog'
import type {
  AutoRefreshConfig,
  BatchOpResult,
  BootstrapPayload,
  CharacterInfo,
  ImportResult,
  ModEntry,
  RepoItem,
  ShortcutEntry,
  UiPrefs,
} from './types'

export const api = {
  bootstrap: () => invoke<BootstrapPayload>('bootstrap'),

  getCharacters: (game: string, includeHidden = false) =>
    invoke<CharacterInfo[]>('get_characters', { game, includeHidden }),

  getMods: (game: string, character: string) => invoke<ModEntry[]>('get_mods', { game, character }),

  toggleMod: (game: string, character: string, folder: string, exclusive = false) =>
    invoke<void>('toggle_mod', { game, character, folder, exclusive }),

  deleteMod: (game: string, character: string, folder: string) =>
    invoke<void>('delete_mod', { game, character, folder }),

  getShortcuts: (modPath: string) => invoke<ShortcutEntry[]>('get_shortcuts', { modPath }),

  updateShortcut: (
    iniPath: string,
    sectionIndex: number,
    sectionName: string,
    rawKey: string,
    newHumanKey: string,
  ) =>
    invoke<void>('update_shortcut', {
      iniPath,
      sectionIndex,
      sectionName,
      rawKey,
      newHumanKey,
    }),

  importPreview: (
    game: string,
    character: string,
    folder: string,
    opts: { dataUrl?: string; filePath?: string },
  ) =>
    invoke<ModEntry>('import_preview', {
      game,
      character,
      folder,
      dataUrl: opts.dataUrl ?? null,
      filePath: opts.filePath ?? null,
    }),

  importArchives: (game: string, character: string, paths: string[]) =>
    invoke<BatchOpResult>('import_archives', { game, character, paths }),

  createCharacter: (game: string, name: string) => invoke<void>('create_character', { game, name }),

  renameCharacter: (game: string, oldName: string, newName: string) =>
    invoke<void>('rename_character', { game, oldName, newName }),

  deleteCharacter: (game: string, name: string) => invoke<void>('delete_character', { game, name }),

  importCharactersJson: (game: string, jsonPath: string) =>
    invoke<ImportResult>('import_characters_json', { game, jsonPath }),

  importCharacterAvatar: (game: string, name: string, imagePath: string) =>
    invoke<void>('import_character_avatar', { game, name, imagePath }),

  toggleCharacterHidden: (game: string, name: string, hidden: boolean) =>
    invoke<void>('toggle_character_hidden', { game, name, hidden }),

  listRepo: () => invoke<RepoItem[]>('list_repo'),

  extractRepoItems: (paths: string[]) => invoke<BatchOpResult>('extract_repo_items', { paths }),

  moveRepoItems: (paths: string[], destCharacterPath: string) =>
    invoke<BatchOpResult>('move_repo_items', { paths, destCharacterPath }),

  deleteRepoItems: (paths: string[]) => invoke<BatchOpResult>('delete_repo_items', { paths }),

  setActiveGame: (game: string) => invoke<void>('set_active_game', { game }),
  setGameFolder: (game: string, folder: string) =>
    invoke<void>('set_game_folder', { game, folder }),
  setGameEnabled: (game: string, enabled: boolean) =>
    invoke<void>('set_game_enabled', { game, enabled }),
  setRepoFolder: (folder: string) => invoke<void>('set_repo_folder', { folder }),
  setAutoRefresh: (config: AutoRefreshConfig) => invoke<void>('set_auto_refresh', { config }),
  setUiPrefs: (prefs: UiPrefs) => invoke<void>('set_ui_prefs', { prefs }),
  triggerRefreshNow: (game: string) => invoke<void>('trigger_refresh_now', { game }),
  openFolder: (path: string) => invoke<void>('open_folder', { path }),
  revealInExplorer: (path: string) => invoke<void>('reveal_in_explorer', { path }),
  setAlwaysOnTop: (onTop: boolean) => invoke<void>('set_always_on_top', { onTop }),

  onRefreshSent: (cb: () => void) => listen<void>('refresh:sent', () => cb()),
  onImportProgress: (cb: (p: { current: number; total: number; name: string }) => void) =>
    listen<{ current: number; total: number; name: string }>('import:progress', (e) =>
      cb(e.payload),
    ),

  pickFolder: async (title: string, defaultPath?: string) => {
    const res = await open({
      title,
      directory: true,
      multiple: false,
      defaultPath: defaultPath || undefined,
    })
    return typeof res === 'string' ? res : null
  },

  pickArchives: async (title = '选择 MOD 压缩包') => {
    const res = await open({
      title,
      multiple: true,
      filters: [{ name: '压缩包', extensions: ['zip', 'rar', '7z'] }],
    })
    if (!res) return []
    return Array.isArray(res) ? res : [res]
  },

  pickImage: async (title = '选择图片') => {
    const res = await open({
      title,
      multiple: false,
      filters: [{ name: '图片文件', extensions: ['png', 'jpg', 'jpeg', 'webp', 'bmp', 'gif'] }],
    })
    return typeof res === 'string' ? res : null
  },

  pickJson: async (title = '选择角色清单 JSON') => {
    const res = await open({
      title,
      multiple: false,
      filters: [{ name: 'JSON', extensions: ['json'] }],
    })
    return typeof res === 'string' ? res : null
  },
}
