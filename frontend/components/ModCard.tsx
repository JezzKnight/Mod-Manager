import { useState } from 'react'
import { Ellipsis, ImagePlus, Keyboard, Maximize2 } from 'lucide-react'
import type { ModEntry } from '../types'

interface Props {
  mod: ModEntry
  onToggle: () => void
  onPreview: (available: boolean) => void
  onInspect: () => void
  onMenu: (x: number, y: number) => void
}

export function ModCard({ mod: m, onToggle, onPreview, onInspect, onMenu }: Props) {
  const [broken, setBroken] = useState(false)
  const hasImage = m.previewUrl && !broken
  return (
    <article
      className="mod"
      data-enabled={!m.disabled}
      onContextMenu={(e) => {
        e.preventDefault()
        onMenu(e.clientX, e.clientY)
      }}
    >
      <div className="cover">
        <button
          className="switch-surface"
          onClick={onToggle}
          aria-label={'切换 ' + m.displayName}
          aria-pressed={!m.disabled}
          title={m.displayName}
        >
          {hasImage ? (
            <img
              src={m.previewUrl!}
              alt=""
              loading="lazy"
              decoding="async"
              onError={() => setBroken(true)}
            />
          ) : (
            <span className="missing">
              <ImagePlus size={27} />
              {broken ? '预览图不可用' : '暂无预览图'}
            </span>
          )}
        </button>
        <div className="card-tools">
          <button
            onClick={() => onPreview(!!hasImage)}
            title={hasImage ? '查看原图' : '添加预览图'}
          >
            {hasImage ? <Maximize2 /> : <ImagePlus />}
          </button>
          <button onClick={onInspect} title="查看快捷键">
            <Keyboard />
          </button>
        </div>
      </div>
      <div className="caption">
        <button className="truncate text-left flex-1" title={m.displayName} onClick={onToggle}>
          {m.displayName}
        </button>
        <button
          className="more icon"
          title="模组操作"
          onClick={(e) => {
            e.stopPropagation()
            const r = e.currentTarget.getBoundingClientRect()
            onMenu(r.right - 180, r.bottom + 4)
          }}
        >
          <Ellipsis size={17} />
        </button>
        <button
          className="switch"
          role="switch"
          aria-checked={!m.disabled}
          aria-label={m.displayName}
          title={m.disabled ? '启用' : '禁用'}
          onClick={onToggle}
        >
          <i />
        </button>
      </div>
    </article>
  )
}
