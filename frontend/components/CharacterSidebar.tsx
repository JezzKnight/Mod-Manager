import { useEffect, useState } from 'react'
import { Check, ChevronsUpDown, ListFilter, Plus, Search, X } from 'lucide-react'
import type { CharacterInfo, GameInfo } from '../types'

interface Props {
  games: GameInfo[]
  activeGame: string
  characters: CharacterInfo[]
  selectedCharacter: string
  loadingChars: boolean
  onSelectGame: (name: string) => void
  onSelectCharacter: (name: string) => void
  onManage: () => void
}

const titles: Record<string, string> = {
  ZMD: 'ENDFIELD',
  MC: 'WUTHERING WAVES',
  ZZZ: 'ZENLESS ZONE ZERO',
  SR: 'HONKAI STAR RAIL',
  YS: 'GENSHIN IMPACT',
}

export function GameMark({ game }: { game: GameInfo }) {
  return (
    <span className="game-mark" style={{ background: game.accent }}>
      <svg viewBox="0 0 32 32" width="27" fill="currentColor" aria-hidden="true">
        {game.iconDir === 'MC' ? (
          <path
            d="M1 16h4l2-5 2 10 3-16 3 19 3-14 2 8 2-6 2 4h7"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinejoin="round"
            fill="none"
          />
        ) : game.iconDir === 'ZZZ' ? (
          <path d="M6 5h22L14 19h10l-4 4H3L17 9H6Zm15 9h9L19 26H6l2-2h10l7-7h-7Z" />
        ) : (
          <path d="M16 2 30 27H2Zm0 9L9 23h14Z" fillRule="evenodd" />
        )}
      </svg>
    </span>
  )
}

export function CharacterSidebar(p: Props) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [onlyMods, setOnlyMods] = useState(false)
  const game = p.games.find((g) => g.name === p.activeGame)
  const list = p.characters.filter(
    (c) =>
      (!onlyMods || c.modCount > 0) && c.name.toLowerCase().includes(query.trim().toLowerCase()),
  )
  useEffect(() => {
    if (!open) return
    const close = () => setOpen(false)
    const escape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close()
    }
    window.addEventListener('click', close)
    window.addEventListener('keydown', escape)
    return () => {
      window.removeEventListener('click', close)
      window.removeEventListener('keydown', escape)
    }
  }, [open])

  return (
    <aside className="sidebar">
      <div className="game-picker">
        <button
          className="game-switch"
          aria-expanded={open}
          title="切换游戏"
          onClick={(e) => {
            e.stopPropagation()
            setOpen(!open)
          }}
        >
          {game && <GameMark game={game} />}
          <span>
            <strong>{p.activeGame || '选择游戏'}</strong>
            <small>{game && titles[game.iconDir]}</small>
          </span>
          <ChevronsUpDown size={16} />
        </button>
        {open && (
          <div className="popover game-menu">
            {p.games
              .filter((g) => g.enabled)
              .map((g) => (
                <button key={g.name} onClick={() => p.onSelectGame(g.name)}>
                  <GameMark game={g} />
                  {g.name}
                  {game === g && <Check size={15} className="ml-auto" />}
                </button>
              ))}
          </div>
        )}
      </div>
      <div className="side-label">
        角色 <span>{p.characters.length}</span>
        <button className="icon ml-auto" onClick={p.onManage} title="管理角色">
          <Plus size={16} />
        </button>
      </div>
      <div className="side-search">
        <label className="search-box">
          <Search size={15} />
          <input
            aria-label="搜索角色"
            placeholder="搜索角色"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {query && (
            <button onClick={() => setQuery('')} title="清除">
              <X size={14} />
            </button>
          )}
        </label>
        <button
          className="icon"
          aria-pressed={onlyMods}
          onClick={() => setOnlyMods(!onlyMods)}
          title="只看有模组的角色"
        >
          <ListFilter size={17} />
        </button>
      </div>
      <div className="roster">
        {p.loadingChars && !list.length ? (
          <p>正在读取角色…</p>
        ) : list.length ? (
          list.map((c) => (
            <button
              key={c.name}
              aria-pressed={c.name === p.selectedCharacter}
              onClick={() => p.onSelectCharacter(c.name)}
            >
              <span className="roster-avatar">
                {c.iconUrl ? (
                  <img loading="lazy" src={c.iconUrl} alt="" />
                ) : (
                  c.name[0].toUpperCase()
                )}
                {c.enabledCount > 0 && <i />}
              </span>
              <span className="truncate">{c.name}</span>
              <small>{c.modCount}</small>
            </button>
          ))
        ) : (
          <p>{p.characters.length ? '没有匹配的角色' : '暂无可见角色'}</p>
        )}
      </div>
    </aside>
  )
}
