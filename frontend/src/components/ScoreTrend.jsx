import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'

const COLORS = {
  overall: '#3b82f6',
  financial: '#10b981',
  meeting: '#8b5cf6',
  responsiveness: '#f59e0b',
}

export default function ScoreTrend({ data, showDimensions = true }) {
  if (!data || data.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-slate-500">
        No trend data available
      </div>
    )
  }

  // Transform data for the chart
  const chartData = data.map(item => ({
    period: item.period_start?.slice(0, 7) || 'Unknown',
    overall: item.overall_score || 0,
    financial: item.financial_score || 0,
    meeting: item.meeting_score || 0,
    responsiveness: item.responsiveness_score || 0,
  })).reverse()

  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={chartData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
        <XAxis
          dataKey="period"
          stroke="#64748b"
          fontSize={12}
          tickFormatter={(value) => {
            const [year, month] = value.split('-')
            const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                               'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            return `${monthNames[parseInt(month) - 1]} '${year.slice(2)}`
          }}
        />
        <YAxis
          stroke="#64748b"
          fontSize={12}
          domain={[0, 100]}
          tickFormatter={(value) => `${value}`}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: '#fff',
            border: '1px solid #e2e8f0',
            borderRadius: '8px',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          }}
          formatter={(value) => [value.toFixed(1), '']}
        />
        <Legend />
        <Line
          type="monotone"
          dataKey="overall"
          name="Overall"
          stroke={COLORS.overall}
          strokeWidth={3}
          dot={{ fill: COLORS.overall, strokeWidth: 2, r: 4 }}
          activeDot={{ r: 6 }}
        />
        {showDimensions && (
          <>
            <Line
              type="monotone"
              dataKey="financial"
              name="Financial"
              stroke={COLORS.financial}
              strokeWidth={2}
              dot={{ fill: COLORS.financial, strokeWidth: 1, r: 3 }}
              strokeDasharray="5 5"
            />
            <Line
              type="monotone"
              dataKey="meeting"
              name="Meeting"
              stroke={COLORS.meeting}
              strokeWidth={2}
              dot={{ fill: COLORS.meeting, strokeWidth: 1, r: 3 }}
              strokeDasharray="5 5"
            />
            <Line
              type="monotone"
              dataKey="responsiveness"
              name="Responsiveness"
              stroke={COLORS.responsiveness}
              strokeWidth={2}
              dot={{ fill: COLORS.responsiveness, strokeWidth: 1, r: 3 }}
              strokeDasharray="5 5"
            />
          </>
        )}
      </LineChart>
    </ResponsiveContainer>
  )
}
