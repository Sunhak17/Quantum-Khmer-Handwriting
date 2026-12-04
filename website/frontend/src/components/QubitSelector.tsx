import type { QubitOption } from '../types'

interface QubitSelectorProps {
  options: QubitOption[]
  value: number | null
  onChange: (n: number) => void
  disabled?: boolean
  loadError?: string | null
  onRetry?: () => void
}

export default function QubitSelector({
  options,
  value,
  onChange,
  disabled = false,
  loadError = null,
  onRetry,
}: QubitSelectorProps) {
  if (loadError) {
    return (
      <div className="mb-4 flex items-center gap-3 text-xs text-rose-600">
        <span>Couldn't load models.</span>
        {onRetry && (
          <button onClick={onRetry} className="font-medium text-slate-600 underline hover:text-slate-800">
            Retry
          </button>
        )}
      </div>
    )
  }
  if (options.length === 0) {
    return <p className="mb-4 text-xs text-slate-400">Loading models…</p>
  }

  const selected = options.find((o) => o.n_qubits === value)
  return (
    <div className="mb-4">
      <div className="flex flex-wrap gap-2">
        {options.map((opt) => (
          <button
            key={opt.n_qubits}
            onClick={() => onChange(opt.n_qubits)}
            disabled={disabled || !opt.ready}
            title={opt.ready ? undefined : 'Model not trained or not exported yet'}
            className={`rounded-md border px-4 py-1.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-40 ${
              value === opt.n_qubits
                ? 'border-red-500 bg-red-500 text-white'
                : 'border-slate-300 bg-white text-slate-600 hover:border-red-300'
            }`}
          >
            {opt.n_qubits} qubits
          </button>
        ))}
      </div>
      {selected?.n_classes && (
        <p className="mt-2 text-xs text-slate-500">
          Knows all {selected.n_classes} characters
          {selected.test_accuracy != null
            ? ` · ${(selected.test_accuracy * 100).toFixed(1)}% accuracy on the test set.`
            : '.'}
        </p>
      )}
    </div>
  )
}
