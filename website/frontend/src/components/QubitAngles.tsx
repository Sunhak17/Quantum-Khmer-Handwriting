interface QubitAnglesProps {
  angles: number[]
}

const PLOT_HEIGHT = 112 // px

function formatAngle(rad: number) {
  return `${rad.toFixed(2)} rad (${Math.round((rad * 180) / Math.PI)}°)`
}

// The CNN squeezes each image into one angle per qubit (0..π); the circuit starts with RY(angle)
// on that qubit. One series -> one hue, no legend; exact values on hover and in the table.
export default function QubitAngles({ angles }: QubitAnglesProps) {
  if (angles.length === 0) return null
  return (
    <div>
      <p className="text-[11px] font-semibold tracking-widest text-slate-400 uppercase">
        What the circuit receives
      </p>
      <p className="mt-1 mb-3 text-xs text-slate-500">
        The CNN turns your drawing into {angles.length} numbers. Each one rotates a qubit (RY gate) by an
        angle between 0 and π before the circuit runs.
      </p>

      <div className="flex gap-2">
        {/* y axis: recessive, three ticks */}
        <div className="relative w-6 shrink-0 text-[10px] text-slate-400" style={{ height: PLOT_HEIGHT }}>
          <span className="absolute -top-1.5 right-0">π</span>
          <span className="absolute top-1/2 right-0 -translate-y-1/2">π/2</span>
          <span className="absolute right-0 -bottom-1.5">0</span>
        </div>

        <div className="relative flex-1">
          <div className="pointer-events-none absolute inset-x-0 top-0 border-t border-slate-100" />
          <div className="pointer-events-none absolute inset-x-0 top-1/2 border-t border-slate-100" />
          <div
            className="relative flex items-end gap-0.5 border-b border-slate-300"
            style={{ height: PLOT_HEIGHT }}
            role="img"
            aria-label={`Rotation angle per qubit: ${angles.map((a, i) => `q${i} ${a.toFixed(2)}`).join(', ')}`}
          >
            {angles.map((a, i) => {
              const frac = Math.min(Math.max(a / Math.PI, 0), 1)
              return (
                // Full-height column is the hit target; the bar inside is the mark.
                <div key={i} className="group relative flex h-full flex-1 items-end justify-center">
                  <div
                    className="w-full max-w-6 rounded-t bg-red-400 group-hover:bg-red-500"
                    style={{ height: `${Math.max(frac * 100, 1)}%` }}
                  />
                  <div className="pointer-events-none absolute bottom-full z-10 mb-1 hidden rounded bg-slate-800 px-2 py-1 text-[11px] whitespace-nowrap text-white shadow group-hover:block">
                    q{i}: {formatAngle(a)}
                  </div>
                </div>
              )
            })}
          </div>
          <div className="mt-1 flex gap-0.5 text-center text-[10px] text-slate-400">
            {angles.map((_, i) => (
              <span key={i} className="flex-1">
                q{i}
              </span>
            ))}
          </div>
        </div>
      </div>

      <details className="mt-2 text-xs text-slate-500">
        <summary className="cursor-pointer select-none hover:text-slate-700">Show values</summary>
        <table className="mt-2 w-full max-w-xs text-left tabular-nums">
          <thead className="text-slate-400">
            <tr>
              <th className="font-medium">Qubit</th>
              <th className="font-medium">Angle</th>
            </tr>
          </thead>
          <tbody className="text-slate-600">
            {angles.map((a, i) => (
              <tr key={i}>
                <td>q{i}</td>
                <td>{formatAngle(a)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  )
}
