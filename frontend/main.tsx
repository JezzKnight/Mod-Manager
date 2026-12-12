/// <reference types="vite/client" />
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { isTauri } from '@tauri-apps/api/core'
import './index.css'
import { App } from './App'

async function start() {
  if ((import.meta.env.DEV || import.meta.env.MODE === 'preview') && !isTauri())
    await import('./preview')
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
}
start()
