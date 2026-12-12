import { Archive, Layers3, Settings2, UsersRound } from 'lucide-react'
import type { NavTab } from '../types'

const pages = [
  ['library', '模组库', Layers3],
  ['characters', '角色', UsersRound],
  ['repository', '仓库', Archive],
  ['settings', '设置', Settings2],
] as const

export function Navigation({
  active,
  onChange,
}: {
  active: NavTab
  onChange: (tab: NavTab) => void
}) {
  return (
    <nav className="navigation" aria-label="主导航">
      {pages.map(([id, label, Icon]) => (
        <button
          key={id}
          aria-current={active === id ? 'page' : undefined}
          onClick={() => onChange(id)}
        >
          <Icon size={16} />
          {label}
        </button>
      ))}
    </nav>
  )
}
