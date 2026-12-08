import { Route, Routes } from 'react-router-dom'

import NavBar from './components/NavBar'
import { usePersistentHistory } from './hooks/usePersistentHistory'
import HistoryPage from './pages/HistoryPage'
import HomePage from './pages/HomePage'
import type { PredictResult } from './types'

export default function App() {
  const { history, add, clear } = usePersistentHistory()

  const addHistoryEntry = (data: PredictResult, nQubits: number) => {
    add({
      ...data,
      id: crypto.randomUUID(),
      nQubits,
      createdAt: new Date().toISOString(),
    })
  }

  return (
    <div className="min-h-screen bg-white">
      <NavBar />
      <Routes>
        <Route path="/" element={<HomePage onPredicted={addHistoryEntry} />} />
        <Route path="/history" element={<HistoryPage entries={history} onClear={clear} />} />
      </Routes>
    </div>
  )
}
