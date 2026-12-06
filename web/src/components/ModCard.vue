<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  mod: { type: Object, required: true },
  /** 没有真实预览图时的兜底 */
  fallback: { type: String, default: '' },
})

const emit = defineEmits(['toggle', 'import'])

// previews/ 目录不入库（体积大、可从本机 MOD 目录重建），
// 所以图片可能 404 —— 失败时退回占位瓦片，而不是露一个破图标
const failed = ref(false)
const hasPreview = computed(() => Boolean(props.mod.preview) && !failed.value)
</script>

<template>
  <div
    class="mod-card"
    :class="{ disabled: !mod.enabled }"
    role="button"
    tabindex="0"
    :aria-pressed="mod.enabled"
    :aria-label="`${mod.name}，${mod.enabled ? '已启用' : '已禁用'}`"
    @click="emit('toggle')"
    @keydown.enter.prevent="emit('toggle')"
    @keydown.space.prevent="emit('toggle')"
    @contextmenu.prevent="emit('import')"
  >
    <div class="thumb">
      <img
        v-if="hasPreview"
        :src="mod.preview"
        :alt="mod.name"
        loading="lazy"
        draggable="false"
        @error="failed = true"
      />
      <!-- 没有真实 preview.png：斜纹占位瓦片，明确表达「这里没有截图」 -->
      <div v-else class="thumb-placeholder"><span>无预览</span></div>

      <button class="thumb-action" @click.stop="emit('import')">更换预览图</button>
    </div>

    <div class="meta">
      <p class="name">{{ mod.name }}</p>
      <div class="row">
        <span class="state"><i class="state-dot" />{{ mod.enabled ? '已启用' : '已禁用' }}</span>
        <button
          class="switch ml-auto"
          :class="{ on: mod.enabled }"
          :aria-label="mod.enabled ? '禁用' : '启用'"
          @click.stop="emit('toggle')"
        />
      </div>
    </div>
  </div>
</template>
