<script setup>
import { computed, onMounted, ref } from 'vue'
import Sidebar from './components/Sidebar.vue'
import TopBar from './components/TopBar.vue'
import ModCard from './components/ModCard.vue'
import PreviewImportDialog from './components/PreviewImportDialog.vue'
import { getCharacters, getMods, importPreview, initBackend, toggleMod } from './backend.js'

const params = new URLSearchParams(location.search)

const games = ref([])
const gameId = ref('')
const characters = ref([])
const characterName = ref('')
const mods = ref([])
const query = ref('')
const layout = ref(params.get('layout') === 'list' ? 'list' : 'grid')
const live = ref(false)
const busy = ref(true)

const dialogOpen = ref(false)
const dialogMod = ref(null)

const current = computed(() => characters.value.find((c) => c.name === characterName.value) ?? null)
const visibleMods = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return mods.value
  return mods.value.filter((m) => m.name.toLowerCase().includes(q))
})
const enabledCount = computed(() => mods.value.filter((m) => m.enabled).length)

async function loadMods() {
  mods.value = characterName.value ? await getMods(gameId.value, characterName.value) : []
}

async function loadCharacters(id) {
  characters.value = await getCharacters(id)
  const wanted = params.get('character')
  const hit = characters.value.find((c) => c.name === wanted)
  characterName.value = hit?.name ?? characters.value[0]?.name ?? ''
  await loadMods()
}

async function pickGame(id) {
  if (id === gameId.value) return
  gameId.value = id
  query.value = ''
  await loadCharacters(id)
}

async function pickCharacter(name) {
  if (name === characterName.value) return
  characterName.value = name
  query.value = ''
  await loadMods()
}

async function toggle(mod) {
  const res = await toggleMod(gameId.value, characterName.value, mod)
  if (!res.ok) {
    console.error('[toggle]', res.error)
    return
  }
  mods.value = res.mods ?? mods.value.map((m) => (m.key === mod.key ? { ...m, enabled: !m.enabled } : m))
}

function askImport(mod) {
  dialogMod.value = mod
  dialogOpen.value = true
}

async function submitImport(dataUrl) {
  const mod = dialogMod.value
  dialogOpen.value = false
  if (!mod) return
  const res = await importPreview(gameId.value, characterName.value, mod, dataUrl)
  if (!res.ok) {
    console.error('[import]', res.error)
    return
  }
  mod.preview = res.preview
}

onMounted(async () => {
  // pywebview 的注入是异步的：给它一点时间，否则会误判成浏览器里的演示模式
  await new Promise((resolve) => {
    if (window.pywebview?.api) return resolve()
    const timer = setTimeout(resolve, 1200)
    window.addEventListener(
      'pywebviewready',
      () => {
        clearTimeout(timer)
        resolve()
      },
      { once: true },
    )
  })

  const boot = await initBackend()
  live.value = boot.live
  games.value = boot.games
  const wantedGame = params.get('game')
  const hit = boot.games.find((g) => g.id === wantedGame)
  gameId.value = hit?.id ?? boot.active ?? ''
  if (!boot.games.some((g) => g.id === gameId.value)) gameId.value = boot.games[0]?.id ?? ''
  await loadCharacters(gameId.value)

  // 截图 / 自查用：?peek=import 直接把「导入预览图」弹窗摊开，?peekmod=关键词 指定哪一个
  if (params.get('peek') === 'import' && mods.value.length) {
    const key = params.get('peekmod') || ''
    dialogMod.value = mods.value.find((m) => m.name.includes(key)) ?? mods.value[0]
    dialogOpen.value = true
  }

  busy.value = false
})
</script>

<template>
  <div class="flex h-full gap-3 p-3">
    <Sidebar
      :games="games"
      :characters="characters"
      :game="gameId"
      :character="characterName"
      :live="live"
      @update:game="pickGame"
      @update:character="pickCharacter"
    />

    <main class="flex min-w-0 flex-1 flex-col gap-3">
      <TopBar
        v-model:query="query"
        v-model:layout="layout"
        :title="current?.name ?? '未选择角色'"
        :subtitle="current ? `${mods.length} 个 MOD · ${enabledCount} 个已启用` : '当前游戏暂无角色'"
        :disabled="!current"
      />

      <div class="min-h-0 flex-1 overflow-y-auto pr-1">
        <div v-if="!current" class="panel grid h-full place-items-center p-10 text-center">
          <div>
            <div class="text-4xl opacity-40">◍</div>
            <p class="mt-3 text-sm" style="color: var(--text-dim)">
              {{ busy ? '正在扫描 MOD 目录…' : '这个游戏还没有角色目录，去设置页指定主文件夹后即可扫描' }}
            </p>
          </div>
        </div>

        <div
          v-else-if="layout === 'grid'"
          class="grid grid-cols-[repeat(auto-fill,minmax(164px,1fr))] gap-3 pb-2"
        >
          <ModCard
            v-for="mod in visibleMods"
            :key="mod.key"
            :mod="mod"
            :fallback="current.icon"
            @toggle="toggle(mod)"
            @import="askImport(mod)"
          />
        </div>

        <div v-else class="flex max-w-[1000px] flex-col gap-2 pb-2">
          <div v-for="mod in visibleMods" :key="mod.key" class="mod-row">
            <span class="row-icon" :class="{ dim: !mod.enabled }">
              <img :src="mod.preview || current.icon" alt="" />
            </span>
            <div class="min-w-0 flex-1">
              <div
                class="truncate text-[13px] font-semibold"
                :style="mod.enabled ? '' : 'color: var(--text-dim)'"
              >
                {{ mod.name }}
              </div>
              <div class="text-[11px]" style="color: var(--text-faint)">
                {{ mod.enabled ? '已启用' : '已禁用' }}
              </div>
            </div>
            <button class="row-action" title="导入预览图" @click="askImport(mod)">⋯</button>
            <button
              class="switch"
              :class="{ on: mod.enabled }"
              :aria-label="mod.enabled ? '禁用' : '启用'"
              @click="toggle(mod)"
            />
          </div>
        </div>

        <p
          v-if="current && visibleMods.length === 0"
          class="py-16 text-center text-sm"
          style="color: var(--text-faint)"
        >
          没有匹配的 MOD
        </p>
      </div>
    </main>

    <PreviewImportDialog
      :open="dialogOpen"
      :mod-name="dialogMod?.name ?? ''"
      :current="dialogMod?.preview ?? ''"
      @close="dialogOpen = false"
      @submit="submitImport"
    />
  </div>
</template>
