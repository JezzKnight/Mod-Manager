// Vite browser preview only. All changes live in memory, native I/O remains unavailable.
import { mockIPC, mockWindows } from '@tauri-apps/api/mocks'
import type { ModEntry } from './types'

const images = import.meta.glob<string>('../resources/icons/*/*.png', {
  eager: true,
  query: '?url',
  import: 'default',
})
const games = [
  { name: '终末地', iconDir: 'ZMD', accent: '#f8d357', folder: 'Endfield/Mods' },
  { name: '鸣潮', iconDir: 'MC', accent: '#85d3ee', folder: 'Wuthering Waves/Mods' },
  { name: '绝区零', iconDir: 'ZZZ', accent: '#ff9044', folder: '' },
].map((g) => ({ ...g, enabled: true }))
const boot = {
  games,
  activeGame: '鸣潮',
  repoFolder: 'Download/Mods',
  baseDir: '',
  autoRefresh: { enabled: true, onFocus: true, immediate: false, hotkeyVk: 121 },
  uiPrefs: { theme: 'dark', layout: 'grid', cardAspect: 'portrait' },
}

const characters: Record<string, string[]> = {
  MC: [
    '共鸣者立绘',
    'Augusta',
    'Baizhi',
    'Camellya',
    'Cantarella',
    'Carlotta',
    'Cartethyia',
    'Changli',
    'Chisa',
    'Iuno',
    'Jinhsi',
    'Phoebe',
    'Shorekeeper',
    'Yinlin',
    'Zani',
  ],
  ZMD: ['管理员', '陈千语', '安塔尔', '佩丽卡', '莱万汀', '伊冯2', '弧光', '狼卫'],
  ZZZ: [],
}
const covers = [
  'Augusta',
  'Carlotta',
  'Iuno',
  'Jinhsi',
  'Cantarella',
  'Camellya',
  'Shorekeeper',
  'Changli',
]
const labels = [
  '奥古斯塔 · 烈日',
  '珂莱塔 · 冬日序曲',
  '尤诺 · 月光',
  '今汐 · 岁主',
  '坎特蕾拉 · 潮汐',
  '椿 · 绽放',
  '守岸人 · 星海',
  '长离 · 离火',
]
const stores = new Map<string, ModEntry[]>()
const icon = (id: string, name: string) =>
  images['../resources/icons/' + id + '/' + name + '.png'] ?? null
function mods(id: string, name: string) {
  const key = id + '/' + name
  if (!stores.has(key)) {
    const count = name === characters[id][0] ? 8 : (characters[id].indexOf(name) * 7) % 6
    stores.set(
      key,
      labels.slice(0, count).map((label, i) => {
        const displayName =
          name === '共鸣者立绘'
            ? label
            : name + ' · ' + ['原色', '冬季', '夜幕', '白昼', '星光', '风铃', '装束', '微光'][i]
        const url = icon(id, name === '共鸣者立绘' ? covers[i] : name)
        return {
          displayName,
          folderName: displayName,
          disabled: i !== 0 || count % 3 === 0,
          path: key + '/' + displayName,
          previewUrl: url,
          previewFullUrl: url,
          previewPath: null,
          fromParent: false,
        }
      }),
    )
  }
  return stores.get(key)!
}

mockWindows('main')
mockIPC(
  (cmd, args) => {
    const a = args as Record<string, string>
    const g = games.find((item) => item.name === a?.game)
    const id = g?.iconDir ?? 'MC'
    switch (cmd) {
      case 'bootstrap':
        return structuredClone(boot)
      case 'get_characters':
        return characters[id].map((name) => {
          const list = mods(id, name)
          return {
            name,
            path: id + '/' + name,
            modCount: list.length,
            enabledCount: list.filter((m) => !m.disabled).length,
            hidden: false,
            iconUrl: icon(id, name === '共鸣者立绘' ? 'Rover Female' : name),
            iconPath: null,
          }
        })
      case 'get_mods':
        return structuredClone(mods(id, a.character))
      case 'toggle_mod': {
        const list = mods(id, a.character)
        list.forEach((m) => {
          if (a.exclusive) m.disabled = m.folderName !== a.folder
          else if (m.folderName === a.folder) m.disabled = !m.disabled
        })
        return structuredClone(list)
      }
      case 'delete_mod': {
        const list = mods(id, a.character)
        stores.set(
          id + '/' + a.character,
          list.filter((m) => m.folderName !== a.folder),
        )
        return
      }
      case 'set_active_game':
        boot.activeGame = a.game
        return
      case 'set_ui_prefs':
        Object.assign(boot.uiPrefs, a.prefs)
        return
      case 'set_auto_refresh':
        Object.assign(boot.autoRefresh, a.config)
        return
      case 'set_game_enabled':
        if (g) g.enabled = !!a.enabled
        if (!games.find((x) => x.name === boot.activeGame)?.enabled)
          boot.activeGame = games.find((x) => x.enabled)?.name ?? ''
        return
      case 'get_shortcuts':
        return [{ label: '切换样式', key: 'Ctrl+5', rawKey: 'ctrl 5' }]
      case 'list_repo':
        return [{ name: '示例模组.zip', path: 'example.zip', isArchive: true, size: 350000 }]
      default:
        throw Error('请在桌面版中使用此功能')
    }
  },
  { shouldMockEvents: true },
)
