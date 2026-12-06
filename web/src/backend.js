/**
 * 后端适配层：同一个界面既能跑真实数据（pywebview 里），也能跑静态演示数据（浏览器里）。
 *
 * - 在 `uv run python tools/preview_web.py` 打开的窗口里，`window.pywebview.api` 存在，
 *   数据来自本机真实目录（见 tools/preview_web.py 的 Api 类）
 * - 直接用浏览器/无头截图打开 web/dist 时没有 pywebview，回退到 data.js 的演示数据，
 *   这样设计稿随时可以截图，不依赖本机 MOD 目录
 */

import { CHARACTERS, GAMES as DEMO_GAMES, modsFor as demoMods } from './data.js'

let api = null
let httpBase = ''

export function isLive() {
  return Boolean(api)
}

/** REST 兜底：`?http=1` 且页面本身由 tools/preview_web.py 的 --serve-only 提供时启用 */
async function httpCall(name, payload) {
  const res = await fetch(`${httpBase}/api/${name}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload ?? {}),
  })
  if (!res.ok) throw new Error(`${name} → HTTP ${res.status}`)
  return res.json()
}

/** @returns {Promise<{live:boolean, games:Array, active:string}>} */
export async function initBackend() {
  const bridge = window.pywebview?.api
  if (bridge) {
    try {
      const boot = await bridge.bootstrap()
      api = bridge
      const games = (boot.games ?? [])
        .filter((g) => g.folder)
        .map((g) => ({ id: g.name, name: g.name, folder: g.folder, count: g.count }))
      return { live: true, games, active: boot.active }
    } catch (err) {
      console.warn('[backend] pywebview 不可用，回退到演示数据', err)
    }
  }
  if (new URLSearchParams(location.search).has('http')) {
    try {
      httpBase = location.origin
      api = { __http: true }
      const boot = await httpCall('bootstrap')
      const games = (boot.games ?? [])
        .filter((g) => g.folder)
        .map((g) => ({ id: g.name, name: g.name, folder: g.folder, count: g.count }))
      return { live: true, games, active: boot.active }
    } catch (err) {
      api = null
      console.warn('[backend] REST 兜底失败，回退到演示数据', err)
    }
  }

  return {
    live: false,
    games: DEMO_GAMES.map((g) => ({ ...g, id: g.id, name: g.name })),
    active: DEMO_GAMES[0]?.id ?? '',
  }
}

export async function getCharacters(gameId) {
  if (isLive()) {
    const list = api.__http ? await httpCall('characters', { game: gameId }) : await api.characters(gameId)
    return list.map((c) => ({ name: c.name, icon: c.icon, count: c.count }))
  }
  return (CHARACTERS[gameId] ?? []).map((c) => ({
    name: c.name,
    icon: c.icon,
    count: demoMods(gameId, c.name).length,
  }))
}

function normalizeLiveMods(mods) {
  return (mods ?? []).map((m) => ({
    key: m.folder,
    folder: m.folder,
    name: m.name,
    enabled: !m.disabled,
    preview: m.preview,
    fromParent: m.fromParent,
  }))
}

export async function getMods(gameId, character) {
  if (isLive()) {
    const raw = api.__http
      ? await httpCall('mods', { game: gameId, character })
      : await api.mods(gameId, character)
    return normalizeLiveMods(raw)
  }
  return demoMods(gameId, character).map((m) => ({
    key: m.id,
    folder: m.id,
    name: m.name,
    enabled: m.enabled,
    preview: m.preview,
  }))
}

/** @returns {Promise<{ok:boolean, error?:string, mods?:Array}>} */
export async function toggleMod(gameId, character, mod) {
  if (isLive()) {
    const res = api.__http
      ? await httpCall('toggle', { game: gameId, character, folder: mod.folder })
      : await api.toggle(gameId, character, mod.folder)
    if (!res?.ok) return { ok: false, error: res?.error ?? '切换失败' }
    return { ok: true, mods: normalizeLiveMods(res.mods) }
  }
  return { ok: true }
}

/** 把图片写成该 MOD 目录下的 preview.png；演示模式下只改内存里的预览图 */
export async function importPreview(gameId, character, mod, dataUrl) {
  if (isLive()) {
    const res = api.__http
      ? await httpCall('import_preview', { game: gameId, character, folder: mod.folder, data_url: dataUrl })
      : await api.import_preview(gameId, character, mod.folder, dataUrl)
    if (!res?.ok) return { ok: false, error: res?.error ?? '导入失败' }
    return { ok: true, preview: res.preview }
  }
  return { ok: true, preview: dataUrl }
}
