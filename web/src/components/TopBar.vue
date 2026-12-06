<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})

const query = defineModel('query', { type: String, default: '' })
const layout = defineModel('layout', { type: String, default: 'grid' })
</script>

<template>
  <header class="panel flex items-center gap-3 px-4 py-3">
    <div class="min-w-0">
      <h1 class="truncate text-[19px] font-bold leading-tight tracking-tight">
        {{ title }}
      </h1>
      <p class="truncate text-[12px] leading-tight" style="color: var(--text-dim)">
        {{ subtitle }}
      </p>
    </div>

    <div class="ml-auto flex items-center gap-2">
      <label class="search" :class="{ 'opacity-50': disabled }">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" stroke-linecap="round" />
        </svg>
        <input
          v-model="query"
          type="text"
          placeholder="搜索 MOD…"
          spellcheck="false"
          :disabled="disabled"
        />
      </label>

      <div class="segmented">
        <button
          class="!px-2.5"
          :class="{ active: layout === 'grid' }"
          title="网格视图"
          @click="layout = 'grid'"
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="7" height="7" rx="1.5" />
            <rect x="14" y="3" width="7" height="7" rx="1.5" />
            <rect x="3" y="14" width="7" height="7" rx="1.5" />
            <rect x="14" y="14" width="7" height="7" rx="1.5" />
          </svg>
        </button>
        <button
          class="!px-2.5"
          :class="{ active: layout === 'list' }"
          title="列表视图"
          @click="layout = 'list'"
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 6h16M4 12h16M4 18h16" stroke-linecap="round" />
          </svg>
        </button>
      </div>
    </div>
  </header>
</template>
