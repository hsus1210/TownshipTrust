import { Link } from 'react-router-dom'
import { FileText } from 'lucide-react'
import { Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import Card from '../components/Card'
import { useBudget, useFinancialMotions } from '../hooks/useApi'
import { longDate, meetingPath } from '../utils/meetings'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']

export default function Financial() {
  const { data: financialMotions, loading } = useFinancialMotions()
  const { data: budget } = useBudget()

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!financialMotions) {
    return <p className="text-center text-slate-500 py-16">Could not load township data.</p>
  }

  // Budget totals by fund
  const budgetByFund = budget?.reduce((acc, item) => {
    const fund = item.fund_name || 'Other'
    acc[fund] = (acc[fund] || 0) + (item.budgeted_amount || 0)
    return acc
  }, {}) || {}

  const pieData = Object.entries(budgetByFund).map(([name, value]) => ({
    name,
    value
  }))

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Financial</h2>
        <p className="text-slate-500 mt-1">
          Budget data and votes on financial items
        </p>
      </div>

      {/* Budget Visualization */}
      <div className="grid grid-cols-2 gap-6">
        <Card title="Budget by Fund">
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={2}
                  dataKey="value"
                  label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                >
                  {pieData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(value) => [`$${value.toLocaleString()}`, 'Amount']}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-64 flex items-center justify-center text-slate-500">
              No budget data available
            </div>
          )}
        </Card>

        <Card title="Recent Financial Votes">
          <div className="space-y-3">
            {financialMotions.length > 0 ? (
              financialMotions.slice(0, 10).map((motion, i) => (
                <div key={motion.id || i} className="p-3 bg-slate-50 rounded-lg">
                  <p className="font-medium text-slate-800">{motion.description}</p>
                  {motion.financial_amount && (
                    <p className="text-sm text-green-600 font-medium">
                      ${motion.financial_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </p>
                  )}
                  <div className="flex items-center justify-between mt-2 text-sm">
                    <Link to={meetingPath(motion)} className="text-primary-700 hover:underline">
                      {longDate(motion.meeting_date)}
                    </Link>
                    <span className="flex items-center gap-2">
                      <span className={`px-2 py-1 rounded text-xs capitalize ${
                        motion.outcome === 'failed'
                          ? 'bg-red-100 text-red-700'
                          : 'bg-slate-200 text-slate-600'
                      }`}>
                        {motion.outcome}
                      </span>
                      <span className={`px-2 py-1 rounded text-xs ${
                        motion.vote_type === 'roll_call'
                          ? 'bg-green-100 text-green-700'
                          : 'bg-slate-200 text-slate-600'
                      }`}>
                        {motion.vote_type === 'roll_call' ? 'Roll Call' : 'Voice Vote'}
                      </span>
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-8 text-slate-500">
                <FileText className="mx-auto mb-2 text-slate-400" size={32} />
                <p>Financial motions will appear here after PDF processing</p>
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}
