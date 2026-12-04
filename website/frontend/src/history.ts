import { useEffect, useState } from 'react'

import type { HistoryEntry, TopPrediction } from './types'

const STORAGE_KEY = 'khmer-hwr:history:v1'
// Each entry carries a small 32x32 PNG, so this stays well under the ~5 MB localStorage quota.
const MAX_ENTRIES = 100

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
const isStr = (v: unknown): v is string => typeof v === 'string'

// Saved entries can come from an older version of the app or be edited by hand, so check every
// field the History page and CSV export read before trusting one.
function isHistoryEntry(v: unknown): v is HistoryEntry {
  if (typeof v !== 'object' || v === null) return false
  const e = v as Record<string, unknown>
  return (
    isStr(e.id) &&
    isStr(e.prediction) &&
    isNum(e.confidence) &&
    isStr(e.classical_prediction) &&
    isNum(e.classical_confidence) &&
    isNum(e.nQubits) &&
    isStr(e.cleaned_image) &&
    (e.createdAt === undefined || isStr(e.createdAt)) &&
    Array.isArray(e.top_predictions) &&
    e.top_predictions.every(
      (t) => typeof t === 'object' && t !== null && isStr((t as TopPrediction).label) && isNum((t as TopPrediction).probability),
    ) &&
    Array.isArray(e.cnn_features) &&
    e.cnn_features.every(isNum)
  )
}

function loadHistory(): HistoryEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(isHistoryEntry)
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
