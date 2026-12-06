<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  modName: { type: String, default: '' },
  current: { type: String, default: '' },
})

const emit = defineEmits(['close', 'submit'])

const fileInput = ref(null)
const preview = ref('')
const error = ref('')
const dragging = ref(false)

function reset() {
  preview.value = ''
  error.value = ''
  dragging.value = false
}

watch(
  () => props.open,
  (open) => {
    if (open) reset()
  },
)

function readFile(file) {
  if (!file) return
  if (!file.type.startsWith('image/')) {
    error.value = '请选择图片文件'
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    preview.value = String(reader.result)
    error.value = ''
  }
  reader.onerror = () => {
    error.value = '读取文件失败'
  }
  reader.readAsDataURL(file)
}

function onPick(event) {
  readFile(event.target.files?.[0])
  event.target.value = ''
}

function onDrop(event) {
  dragging.value = false
  readFile(event.dataTransfer?.files?.[0])
}

async function pasteImage() {
  try {
    const items = await navigator.clipboard.read()
    for (const item of items) {
      const type = item.types.find((t) => t.startsWith('image/'))
      if (type) {
        readFile(new File([await item.getType(type)], 'clipboard.png', { type }))
        return
      }
    }
    error.value = '剪贴板里没有图片'
  } catch (err) {
    error.value = `读取剪贴板失败：${err.message ?? err}`
  }
}

function onPaste(event) {
  if (!props.open) return
  const items = event.clipboardData?.items
  if (!items) return
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      readFile(item.getAsFile())
      event.preventDefault()
      return
    }
  }
}

window.addEventListener('paste', onPaste)
onBeforeUnmount(() => window.removeEventListener('paste', onPaste))

function confirm() {
  if (!preview.value) return
  emit('submit', preview.value)
}
</script>

<template>
  <div v-if="open" class="dialog-mask" @click.self="emit('close')">
    <div class="dialog">
      <header>
        <h2>更换预览图</h2>
        <p>{{ modName }}</p>
      </header>

      <div
        class="drop-zone"
        :class="{ dragging }"
        @click="fileInput?.click()"
        @dragover.prevent="dragging = true"
        @dragleave.prevent="dragging = false"
        @drop.prevent="onDrop"
      >
        <img v-if="preview" :src="preview" alt="待导入的预览图" />
        <img v-else-if="current" :src="current" alt="当前预览图" class="is-current" />
        <div v-else class="empty">拖入图片 / 点击选择</div>
        <span v-if="preview" class="tag">新图</span>
        <span v-else-if="current" class="tag">当前</span>
      </div>

      <div class="hint">
        <span>保存后会写成该 MOD 目录下的 <code>preview.png</code></span>
        <button class="link" @click="pasteImage">从剪贴板粘贴 (Ctrl+V)</button>
      </div>

      <p v-if="error" class="error">{{ error }}</p>

      <footer>
        <button class="btn" @click="emit('close')">取消</button>
        <button class="btn primary" :disabled="!preview" @click="confirm">保存</button>
      </footer>

      <input ref="fileInput" type="file" accept="image/*" hidden @change="onPick" />
    </div>
  </div>
</template>
