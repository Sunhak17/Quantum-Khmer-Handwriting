import { useEffect, useState } from 'react'

import type { HistoryEntry } from './types'

const STORAGE_KEY = 'khmer-hwr:history:v1'
// Each entry carries a small 32x32 PNG, so this stays well under the ~5 MB localStorage quota.
const MAX_ENTRIES = 100

function loadHistory(): HistoryEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(
      (e): e is HistoryEntry =>
        typeof e === 'object' && e !== null && typeof e.id === 'string' && typeof e.prediction === 'string',
    )
  } catch {
    return []
  }
}

function saveHistory(entries: HistoryEntry[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries))
  } catch {
    // Quota exceeded or storage disabled (e.g. private mode): keep history in memory only.
  }
}

export function usePersistentHistory() {
  const [history, setHistory] = useState<HistoryEntry[]>(loadHistory)

  useEffect(() => {
    saveHistory(history)
  }, [history])

  const add = (entry: HistoryEntry) => setHistory((h) => [entry, ...h].slice(0, MAX_ENTRIES))
  const clear = () => setHistory([])

  return { history, add, clear }
}
