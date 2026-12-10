import createPlotlyComponent from 'react-plotly.js/factory'
import Plotly from 'plotly.js-basic-dist-min'

const Plot = createPlotlyComponent(Plotly)

export default function ChartImpl({ figure, height }) {
  return (
    <Plot data={figure.data} layout={{ ...figure.layout, autosize: true, height }} config={{ displayModeBar: false, responsive: true }}
      useResizeHandler style={{ width: '100%' }} />
  )
}
