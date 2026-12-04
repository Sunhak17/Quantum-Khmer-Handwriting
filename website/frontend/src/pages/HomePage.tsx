import { useEffect, useRef, useState } from 'react'

import { DEFAULT_MAX_IMAGE_BYTES, fetchMaxImageBytes, fetchQubitOptions, predict as predictApi } from '../api/client'
import DrawCanvas from '../components/DrawCanvas'
import type { DrawCanvasHandle } from '../components/DrawCanvas'
import QubitSelector from '../components/QubitSelector'
import ResultPanel from '../components/ResultPanel'
import UploadImage from '../components/UploadImage'
import type { UploadImageHandle } from '../components/UploadImage'
import type { PredictResult, QubitOption } from '../types'

type InputMode = 'draw' | 'upload'

interface HomePageProps {
  onPredicted: (result: PredictResult, nQubits: number) => void
}

export default function HomePage({ onPredicted }: HomePageProps) {
  const canvasHandleRef = useRef<DrawCanvasHandle>(null)
  const uploadHandleRef = useRef<UploadImageHandle>(null)
  const [mode, setMode] = useState<InputMode>('draw')
  const [hasDrawing, setHasDrawing] = useState(false)
  const [hasUpload, setHasUpload] = useState(false)
  const [qubitOptions, setQubitOptions] = useState<QubitOption[]>([])
  const [optionsError, setOptionsError] = useState<string | null>(null)
  const [maxImageBytes, setMaxImageBytes] = useState(DEFAULT_MAX_IMAGE_BYTES)
  const [nQubits, setNQubits] = useState<number | null>(null)
  const [result, setResult] = useState<PredictResult | null>(null)
  const [resultQubits, setResultQubits] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const hasContent = mode === 'draw' ? hasDrawing : hasUpload

  const switchMode = (next: InputMode) => {
    if (next === mode) return
    setMode(next)
    canvasHandleRef.current?.clear()
    uploadHandleRef.current?.clear()
    setResult(null)
    setError(null)
  }

  const loadQubitOptions = () => {
    fetchQubitOptions()
      .then((options) => {
        setQubitOptions(options)
        // Default to the smallest model that is actually ready to serve.
        const firstReady = options.find((o) => o.ready)
        setNQubits((current) =>
          current !== null && options.some((o) => o.ready && o.n_qubits === current)
            ? current
            : (firstReady?.n_qubits ?? null),
        )
      })
      .catch((e: Error) => setOptionsError(e.message))
  }

  useEffect(() => {
    loadQubitOptions()
    fetchMaxImageBytes().then(setMaxImageBytes)
  }, [])

  useEffect(() => {
    if (mode !== 'draw') return
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && e.key.toLowerCase() === 'z' && !loading) {
        e.preventDefault()
        canvasHandleRef.current?.undo()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [mode, loading])

  const clearCanvas = () => {
    canvasHandleRef.current?.clear()
    uploadHandleRef.current?.clear()
    setResult(null)
    setError(null)
  }

  const runPredict = () => {
    const image =
      mode === 'draw' ? canvasHandleRef.current?.getDataUrl() : uploadHandleRef.current?.getDataUrl()
    if (!image || nQubits === null) return
    const predictedQubits = nQubits
    setLoading(true)
    setError(null)
    predictApi(image, predictedQubits)
      .then((data) => {
        setResult(data)
        setResultQubits(predictedQubits)
        onPredicted(data, predictedQubits)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }

  return (
    <main className="space-y-6 px-8 py-6">
      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section>
          <h2 className="mb-2 text-sm font-semibold text-slate-600">Qubit count</h2>
          <QubitSelector
            options={qubitOptions}
            value={nQubits}
            onChange={setNQubits}
            disabled={loading}
            loadError={optionsError}
            onRetry={() => {
              setOptionsError(null)
              loadQubitOptions()
            }}
          />

          <div className="mb-2 flex w-fit rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-medium">
            <button
              onClick={() => switchMode('draw')}
              disabled={loading}
              className={`rounded-md px-3 py-1 disabled:cursor-not-allowed disabled:opacity-40 ${
                mode === 'draw' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500'
              }`}
            >
              Draw
            </button>
            <button
              onClick={() => switchMode('upload')}
              disabled={loading}
              className={`rounded-md px-3 py-1 disabled:cursor-not-allowed disabled:opacity-40 ${
                mode === 'upload' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500'
              }`}
            >
              Upload
            </button>
          </div>
          <h2 className="mb-2 text-sm font-semibold text-slate-600">
            {mode === 'draw' ? 'Draw a Khmer letter' : 'Upload a Khmer letter'}
          </h2>
          {mode === 'draw' ? (
            <DrawCanvas ref={canvasHandleRef} onDrawingChange={setHasDrawing} disabled={loading} />
          ) : (
            <UploadImage
              ref={uploadHandleRef}
              onImageChange={setHasUpload}
              disabled={loading}
              maxBytes={maxImageBytes}
            />
          )}
          <div className="mt-3 flex gap-2">
            <button
              onClick={clearCanvas}
              disabled={loading}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Clear
            </button>
            {mode === 'draw' && (
              <button
                onClick={() => canvasHandleRef.current?.undo()}
                disabled={!hasDrawing || loading}
                title="Undo last stroke (Ctrl/⌘+Z)"
                className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Undo
              </button>
            )}
            <button
              onClick={runPredict}
              disabled={!hasContent || loading || nQubits === null}
              className="rounded-lg bg-red-500 px-4 py-2 text-sm font-medium text-white hover:bg-red-600 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {loading ? 'Predicting' : 'Predict'}
            </button>
          </div>
        </section>

        <ResultPanel result={result} nQubits={resultQubits} />
      </div>
    </main>
  )
}
