import type { PredictResult } from './api'

export interface HistoryEntry extends PredictResult {
  id: string
  nQubits: number
  createdAt: string
}
