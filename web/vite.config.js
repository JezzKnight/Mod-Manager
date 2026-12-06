import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// 相对 base：打包后前端产物是以 file:// 方式被 pywebview 加载的，
// 用绝对路径 "/assets/..." 会解析到磁盘根目录而 404。
export default defineConfig({
  base: './',
  plugins: [vue(), tailwindcss()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
})
