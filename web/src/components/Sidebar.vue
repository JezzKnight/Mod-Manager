<script setup>
import { reactive } from 'vue'

defineProps({
  games: { type: Array, required: true },
  characters: { type: Array, required: true },
  game: { type: String, default: '' },
  character: { type: String, default: '' },
  live: { type: Boolean, default: false },
})

defineEmits(['update:game', 'update:character'])

// 真实数据里不少角色没有头像文件（新角色 / 中文目录名），加载失败就退回首字
const broken = reactive({})
function initial(name) {
  return (name || '?').trim().slice(0, 1).toUpperCase()
}
</script>

<template>
  <aside class="panel flex w-[252px] shrink-0 flex-col overflow-hidden">
    <!-- 品牌 -->
    <div class="flex items-center gap-2.5 px-4 pb-3 pt-4">
      <div class="brand-mark">M</div>
      <div class="min-w-0">
        <div class="text-[14px] font-bold leading-tight">MOD Manager</div>
        <div class="text-[11px] leading-tight" style="color: var(--text-faint)">
          v2.6.2 · {{ live ? '真实数据' : '原型数据' }}
        </div>
      </div>
    </div>

    <!-- 游戏切换 -->
    <div class="flex gap-1.5 px-3 pb-3">
      <button
        v-for="g in games"
        :key="g.id"
        class="chip flex-1 justify-center"
        :class="{ active: game === g.id }"
        :title="g.folder || g.name"
        @click="$emit('update:game', g.id)"
      >
        {{ g.name }}
      </button>
    </div>

    <div class="px-4 pb-2">
      <span class="section-label">角色 · {{ characters.length }}</span>
    </div>

    <!-- 角色列表 -->
    <nav class="min-h-0 flex-1 space-y-0.5 overflow-y-auto px-2 pb-2">
      <button
        v-for="c in characters"
        :key="c.name"
        class="char-item"
        :class="{ active: character === c.name }"
        @click="$emit('update:character', c.name)"
      >
        <img
          v-if="c.icon && !broken[c.name]"
          :src="c.icon"
          :alt="c.name"
          loading="lazy"
          @error="broken[c.name] = true"
        />
        <span v-else class="char-fallback" :title="c.name">{{ initial(c.name) }}</span>
        <span class="min-w-0 flex-1 truncate">{{ c.name }}</span>
        <span class="text-[11px] tabular-nums" style="color: var(--text-faint)">
          {{ c.count ?? 0 }}
        </span>
      </button>

      <p
        v-if="characters.length === 0"
        class="px-3 py-6 text-center text-[12px] leading-relaxed"
        style="color: var(--text-faint)"
      >
        暂无角色
      </p>
    </nav>

    <div
      class="border-t px-4 py-2.5 text-[11px]"
      style="border-color: var(--border-soft); color: var(--text-faint)"
    >
      {{ live ? '已连接本机 MOD 目录' : '演示数据 · 未接后端' }}
    </div>
  </aside>
</template>

<style scoped>
.brand-mark {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  flex: none;
  border-radius: 8px;
  font-weight: 800;
  font-size: 15px;
  color: var(--accent-text);
  background: var(--accent);
}
</style>
