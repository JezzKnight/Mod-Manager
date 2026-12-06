/**
 * 原型数据。
 *
 * - 角色头像来自 resources/icons（构建前由 tools/sync_web_icons.py 同步到 web/public/icons）
 * - 鸣朝的 MOD 直接用本机真实 MOD 目录：名称、启用状态、preview.png 都来自
 *   tools/sync_web_previews.py 生成的清单，所以卡片上看到的就是真实 MOD
 * - 终末地（ZMD）没有对应的 MOD 目录，用占位数据 + 角色立绘兜底
 */

import previews from './data/previews.generated.js'

export const GAMES = [
  { id: 'zmd', name: '终末地', dir: 'ZMD', count: 24 },
  { id: 'mc', name: '鸣朝', dir: 'MC', count: 46 },
  { id: 'zzz', name: '绝区零', dir: 'ZZZ', count: 0 },
]

const zmd = [
  '阿列什', '埃特拉', '艾尔黛拉', '艾维文娜', '安塔尔', '别礼', '陈千语',
  '大潘', '管理员', '弧光', '洁尔佩塔', '骏卫', '卡契尔', '莱万汀',
  '狼卫', '黎风', '佩丽卡', '秋栗', '赛希', '汤汤', '伊冯2', '萤石',
  '余烬', '昼雪',
]

const mc = [
  'Aemeath', 'Augusta', 'Baizhi', 'Brant', 'Calcharo', 'Camellya',
  'Cantarella', 'Carlotta', 'Cartethyia', 'Changli', 'Chisa', 'Chixia',
  'Ciaccona', 'Danjin', 'Encore', 'Galbrena', 'Iuno', 'Jianxin', 'Jinhsi',
  'Jiyan', 'Lingyang', 'Lumi', 'Lupa', 'Mortefi', 'Phoebe', 'Phrolova',
  'Qiuyuan', 'Roccia', 'Rover Female', 'Sanhua', 'Shorekeeper', 'Taoqi',
  'Verina', 'Xiangli', 'YangYang', 'Yinlin', 'Youhu', 'Yuanwu', 'Zani',
  'Zhezhi',
]

export const CHARACTERS = {
  zmd: zmd.map((name) => ({ name, icon: `icons/ZMD/${name}.png` })),
  mc: mc.map((name) => ({ name, icon: `icons/MC/${name}.png` })),
  zzz: [],
}

/** 终末地的占位 MOD 名，刻意模仿 3DMigoto 生态里的真实形态 */
const MOD_POOL = [
  '[Nox] 夏日泳装 v2.1',
  '[Kira] 暗夜礼服 v1.3',
  '武器特效 - 冰晶',
  '[Miko] 学院制服 v1.0',
  '替换武器模型',
  '[Luna] 旗袍皮肤 v3.0',
  '发光眼睛',
  '[Aria] 机甲风 v1.2',
  '发型替换 - 双马尾',
  '[Yuki] 女仆装 v1.1',
  '武器发光 mod',
  '[Sora] 巫女服 v2.0',
]

/** 用角色名做种，保证同一角色每次渲染出同一批占位数据 */
function hash(str) {
  let h = 2166136261
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return Math.abs(h)
}

/**
 * @param {string} gameId   'zmd' | 'mc' | 'zzz'
 * @param {string} characterName
 * @returns {Array<{id:string,name:string,enabled:boolean,preview:string|null}>}
 */
export function modsFor(gameId, characterName) {
  if (!characterName) return []

  const real = previews[gameId]?.[characterName]
  if (real?.length) {
    return real.map((m, i) => ({
      id: `${characterName}-${i}`,
      name: m.name,
      enabled: m.enabled,
      preview: m.preview,
    }))
  }

  const seed = hash(characterName)
  const count = 4 + (seed % 9)
  const out = []
  for (let i = 0; i < count; i++) {
    const name = MOD_POOL[(seed + i * 7) % MOD_POOL.length]
    out.push({
      id: `${characterName}-${i}`,
      name: i < MOD_POOL.length ? name : `${name} (${i})`,
      enabled: (seed + i) % 3 !== 0,
      preview: null,
    })
  }
  return out
}
