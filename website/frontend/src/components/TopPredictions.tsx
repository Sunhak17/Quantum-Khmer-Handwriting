import type { TopPrediction } from '../types'

interface TopPredictionsProps {
  predictions: TopPrediction[]
}

// Ranked horizontal bars: one series, so one hue and no legend; values stay in text ink.
export default function TopPredictions({ predictions }: TopPredictionsProps) {
  if (predictions.length === 0) return null
  return (
    <div>
      <p className="mb-2 text-[11px] font-semibold tracking-widest text-slate-400 uppercase">
        Quantum top {predictions.length}
      </p>
      <ol className="space-y-1.5">
        {predictions.map((p, i) => {
          const pct = p.probability * 100
          return (
            <li
              key={`${p.label}-${i}`}
              className="grid grid-cols-[2rem_1fr_3.5rem] items-center gap-3 rounded px-1 py-0.5 hover:bg-slate-50"
              title={`${p.label}: ${pct.toFixed(1)}%`}
            >
              <span className={`khmer-text text-2xl leading-none ${i === 0 ? 'font-bold text-slate-900' : 'text-slate-600'}`}>
                {p.label}
              </span>
              <div className="h-2 overflow-hidden bg-slate-100">
                <div
                  className={`h-full rounded-r ${i === 0 ? 'bg-red-500' : 'bg-red-300'}`}
                  style={{ width: `${Math.max(pct, 0.5)}%` }}
                />
              </div>
              <span className="text-right text-xs text-slate-600 tabular-nums">
                {pct < 1 ? '<1' : pct.toFixed(0)}%
              </span>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
