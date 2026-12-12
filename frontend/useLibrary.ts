import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import type { CharacterInfo, ModEntry, ToastItem } from './types'

type Toast = (type: ToastItem['type'], title: string, message?: string) => void

// A scan is only valid for the current game, selected character and revision.
export function useLibrary(game: string, folder: string, toast: Toast) {
  const [characters, setCharacters] = useState<CharacterInfo[]>([])
  const [selectedCharacter, select] = useState('')
  const [result, setResult] = useState<{ owner: string; mods: ModEntry[] } | null>(null)
  const owner = JSON.stringify([game, folder, selectedCharacter])
  const mods = result?.owner === owner ? result.mods : []
  const [loadingChars, setLoadingChars] = useState(false)
  const [loadingMods, setLoadingMods] = useState(false)
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision((r) => r + 1), [])
  const writing = useRef(false)
  const [importProgress, setImportProgress] = useState<{
    current: number
    total: number
    name: string
  } | null>(null)

  useEffect(() => {
    if (!game || !folder) {
      setCharacters([])
      select('')
      setLoadingChars(false)
      return
    }
    let live = true
    setLoadingChars(true)
    api
      .getCharacters(game)
      .then((list) => {
        if (!live) return
        setCharacters(list)
        const saved = localStorage.getItem('character:' + game)
        select(
          (name) =>
            [name, saved].find((n) => list.some((c) => c.name === n)) || list[0]?.name || '',
        )
      })
      .catch((e) => {
        if (live) {
          setCharacters([])
          select('')
          toast('error', '读取角色失败', String(e))
        }
      })
      .finally(() => {
        if (live) setLoadingChars(false)
      })
    return () => {
      live = false
    }
  }, [game, folder, revision, toast])

  useEffect(() => {
    if (!selectedCharacter || !folder) {
      setResult(null)
      setLoadingMods(false)
      return
    }
    let live = true
    setLoadingMods(true)
    api
      .getMods(game, selectedCharacter)
      .then((list) => {
        if (live) setResult({ owner, mods: list })
      })
      .catch((e) => {
        if (live) {
          setResult(null)
          toast('error', '读取模组失败', String(e))
        }
      })
      .finally(() => {
        if (live) setLoadingMods(false)
      })
    return () => {
      live = false
    }
  }, [game, folder, selectedCharacter, owner, revision, toast])

  function reset() {
    select('')
    setCharacters([])
    setResult(null)
  }

  function selectCharacter(name: string) {
    if (name === selectedCharacter) return
    localStorage.setItem('character:' + game, name)
    setResult(null)
    select(name)
  }

  async function mutate(action: () => Promise<unknown>) {
    if (writing.current) {
      toast('info', '正在写入文件，请稍候')
      return
    }
    writing.current = true
    try {
      await action()
    } catch (e) {
      toast('error', '操作失败', String(e))
    } finally {
      writing.current = false
      refresh()
    }
  }

  function toggleMod(m: ModEntry, exclusive = false) {
    return mutate(() => api.toggleMod(game, selectedCharacter, m.folderName, exclusive))
  }
  function deleteMod(m: ModEntry) {
    return mutate(async () => {
      await api.deleteMod(game, selectedCharacter, m.folderName)
      toast('info', '已删除模组', m.displayName)
    })
  }
  function install(paths: string[]) {
    if (!selectedCharacter) {
      toast('info', '请先选择目标角色')
      return
    }
    if (!paths.length) return
    return mutate(async () => {
      setImportProgress({ current: 0, total: paths.length, name: selectedCharacter })
      try {
        const result = await api.importArchives(game, selectedCharacter, paths)
        if (result.succeeded.length)
          toast('success', '已导入 ' + result.succeeded.length + ' 个模组', selectedCharacter)
        if (result.failed.length) toast('error', '导入失败', result.failed.join('；'))
      } finally {
        setImportProgress(null)
      }
    })
  }

  return {
    characters,
    selectedCharacter,
    mods,
    loadingChars,
    loadingMods,
    importProgress,
    setImportProgress,
    refresh,
    reset,
    selectCharacter,
    toggleMod,
    deleteMod,
    install,
  }
}
