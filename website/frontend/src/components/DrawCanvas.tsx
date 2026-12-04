import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react'
import type { PointerEvent as ReactPointerEvent } from 'react'

const CANVAS_WIDTH = 640
const CANVAS_HEIGHT = 256
const LINE_WIDTH = 14

type Point = { x: number; y: number }
type Stroke = Point[]

export interface DrawCanvasHandle {
  getDataUrl: () => string
  clear: () => void
  undo: () => void
}

interface DrawCanvasProps {
  onDrawingChange: (hasDrawing: boolean) => void
  disabled?: boolean
}

function setPen(ctx: CanvasRenderingContext2D) {
  ctx.strokeStyle = 'black'
  ctx.fillStyle = 'black'
  ctx.lineWidth = LINE_WIDTH
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
}

function drawDot(ctx: CanvasRenderingContext2D, p: Point) {
  ctx.beginPath()
  ctx.arc(p.x, p.y, LINE_WIDTH / 2, 0, Math.PI * 2)
  ctx.fill()
}

function drawSegment(ctx: CanvasRenderingContext2D, from: Point, to: Point) {
  ctx.beginPath()
  ctx.moveTo(from.x, from.y)
  ctx.lineTo(to.x, to.y)
  ctx.stroke()
}

const DrawCanvas = forwardRef<DrawCanvasHandle, DrawCanvasProps>(function DrawCanvas(
  { onDrawingChange, disabled = false },
  ref,
) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const strokesRef = useRef<Stroke[]>([])
  // The pointer currently drawing; other pointers (a second finger, palm) are ignored.
  const activePointerRef = useRef<number | null>(null)

  const getCtx = () => canvasRef.current?.getContext('2d') ?? null

  const redraw = () => {
    const ctx = getCtx()
    if (!ctx) return
    ctx.fillStyle = 'white'
    ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
    setPen(ctx)
    for (const stroke of strokesRef.current) {
      drawDot(ctx, stroke[0])
      for (let i = 1; i < stroke.length; i++) drawSegment(ctx, stroke[i - 1], stroke[i])
    }
  }

  useEffect(() => {
    redraw()
  }, [])

  useImperativeHandle(ref, () => ({
    getDataUrl: () => canvasRef.current?.toDataURL('image/png') ?? '',
    clear: () => {
      strokesRef.current = []
      activePointerRef.current = null
      redraw()
      onDrawingChange(false)
    },
    undo: () => {
      if (strokesRef.current.length === 0) return
      strokesRef.current = strokesRef.current.slice(0, -1)
      activePointerRef.current = null
      redraw()
      onDrawingChange(strokesRef.current.length > 0)
    },
  }))

  const toCanvasPoint = (clientX: number, clientY: number): Point => {
    const rect = canvasRef.current!.getBoundingClientRect()
    return {
      x: ((clientX - rect.left) / rect.width) * CANVAS_WIDTH,
      y: ((clientY - rect.top) / rect.height) * CANVAS_HEIGHT,
    }
  }

  const onPointerDown = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    if (disabled || activePointerRef.current !== null) return
    if (e.pointerType === 'mouse' && e.button !== 0) return
    e.preventDefault()
    e.currentTarget.setPointerCapture(e.pointerId)
    activePointerRef.current = e.pointerId

    const p = toCanvasPoint(e.clientX, e.clientY)
    strokesRef.current = [...strokesRef.current, [p]]
    const ctx = getCtx()
    if (ctx) {
      setPen(ctx)
      drawDot(ctx, p)
    }
    onDrawingChange(true)
  }

  const onPointerMove = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    if (e.pointerId !== activePointerRef.current) return
    e.preventDefault()
    const stroke = strokesRef.current[strokesRef.current.length - 1]
    const ctx = getCtx()
    if (!stroke || !ctx) return
    setPen(ctx)
    // Stylus/touch hardware reports more points than one per frame; use them all for smooth lines.
    const events = e.nativeEvent.getCoalescedEvents?.() ?? []
    const samples = events.length > 0 ? events : [e.nativeEvent]
    for (const s of samples) {
      const p = toCanvasPoint(s.clientX, s.clientY)
      drawSegment(ctx, stroke[stroke.length - 1], p)
      stroke.push(p)
    }
  }

  const endStroke = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    if (e.pointerId !== activePointerRef.current) return
    activePointerRef.current = null
    if (e.currentTarget.hasPointerCapture(e.pointerId)) {
      e.currentTarget.releasePointerCapture(e.pointerId)
    }
  }

  return (
    <div className="relative w-full max-w-160">
      <canvas
        ref={canvasRef}
        width={CANVAS_WIDTH}
        height={CANVAS_HEIGHT}
        aria-label="Drawing area: draw one Khmer letter"
        className={`h-64 w-full touch-none rounded-xl border-2 border-dashed border-slate-300 bg-white ${
          disabled ? 'cursor-not-allowed opacity-50' : 'cursor-crosshair'
        }`}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={endStroke}
        onPointerCancel={endStroke}
      />
      {disabled && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm font-medium text-slate-500">
          Predicting…
        </div>
      )}
    </div>
  )
})

export default DrawCanvas
