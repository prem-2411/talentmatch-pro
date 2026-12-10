import { lazy, Suspense } from 'react'

// Plotly is large, so it is loaded only when a chart is actually shown.
const ChartImpl = lazy(() => import('./ChartImpl.jsx'))

export default function Chart({ figure, height = 280 }) {
  if (!figure?.data?.length) return <p className="py-10 text-center text-sm text-ink-mute">Not enough data yet.</p>
  return (
    <Suspense fallback={<div className="flex items-center justify-center text-sm text-ink-mute" style={{ height }}>Loading chart…</div>}>
      <ChartImpl figure={figure} height={height} />
    </Suspense>
  )
}
