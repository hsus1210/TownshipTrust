import { DollarSign, TrendingUp, FileText, AlertCircle } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend
} from 'recharts'
import Card from '../components/Card'
import TrustGauge from '../components/TrustGauge'
import { useDashboard, useBudget, useFinancialMotions, useScoreBreakdown } from '../hooks/useApi'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']

function ScoreDetail({ label, score, description }) {
  return (
    <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
      <div>
        <p className="font-medium text-slate-800">{label}</p>
        <p className="text-sm text-slate-500">{description}</p>
      </div>
      <div className="text-right">
        <p className="text-2xl font-bold" style={{
          color: score >= 80 ? '#10b981' : score >= 60 ? '#22c55e' : score >= 40 ? '#eab308' : '#ef4444'
        }}>
          {score.toFixed(0)}
        </p>
        <p className="text-xs text-slate-400">/ 100</p>
      </div>
    </div>
  )
}

export default function Financial() {
  const { data: dashboard, loading } = useDashboard()
  const { data: financialMotions } = useFinancialMotions()
  const { data: budget } = useBudget()
  const { data: scoreData } = useScoreBreakdown()

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  // Sample budget data for visualization
  const budgetByFund = budget?.reduce((acc, item) => {
    const fund = item.fund_name || 'Other'
    acc[fund] = (acc[fund] || 0) + (item.budgeted_amount || 0)
    return acc
  }, {}) || {}

  const pieData = Object.entries(budgetByFund).map(([name, value]) => ({
    name,
    value
  }))

  // Get score breakdown from API or use defaults
  const scoreBreakdown = scoreData?.financial?.components || {
    budget_clarity: 50,
    vote_recording: 50,
    contract_disclosure: 50,
    variance_explanation: 50,
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Financial Transparency</h2>
        <p className="text-slate-500 mt-1">
          Budget clarity, voting records, and contract disclosure
        </p>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Main Score */}
        <Card title="Financial Score" className="col-span-1">
          <div className="flex flex-col items-center py-4">
            <TrustGauge
              score={dashboard?.financial_score || 0}
              label="Financial Transparency"
              size="large"
            />
            <p className="text-sm text-slate-500 mt-4 text-center">
              Weight: 30% of overall trust score
            </p>
          </div>
        </Card>

        {/* Score Breakdown */}
        <Card title="Score Components" className="col-span-2">
          <div className="grid grid-cols-2 gap-4">
            <ScoreDetail
              label="Budget Clarity"
              score={scoreBreakdown.budget_clarity}
              description="GL codes and itemization"
            />
            <ScoreDetail
              label="Vote Recording"
              score={scoreBreakdown.vote_recording}
              description="Roll calls on financial items"
            />
            <ScoreDetail
              label="Contract Disclosure"
              score={scoreBreakdown.contract_disclosure}
              description="Public voting on contracts"
            />
            <ScoreDetail
              label="Variance Explanation"
              score={scoreBreakdown.variance_explanation}
              description="Budget variance documentation"
            />
          </div>
        </Card>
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
            {financialMotions && financialMotions.length > 0 ? (
              financialMotions.slice(0, 5).map((motion, i) => (
                <div key={motion.id || i} className="p-3 bg-slate-50 rounded-lg">
                  <p className="font-medium text-slate-800">{motion.description}</p>
                  {motion.financial_amount && (
                    <p className="text-sm text-green-600 font-medium">
                      ${motion.financial_amount.toLocaleString()}
                    </p>
                  )}
                  <div className="flex items-center justify-between mt-2 text-sm">
                    <span className="text-slate-500">{motion.meeting_date}</span>
                    <span className={`px-2 py-1 rounded text-xs ${
                      motion.vote_type === 'roll_call'
                        ? 'bg-green-100 text-green-700'
                        : 'bg-slate-200 text-slate-600'
                    }`}>
                      {motion.vote_type === 'roll_call' ? 'Roll Call' : 'Voice Vote'}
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

      {/* Recommendations */}
      <Card title="Recommendations for Improvement">
        <div className="space-y-3">
          <div className="flex items-start gap-3 p-4 bg-amber-50 rounded-lg border border-amber-200">
            <AlertCircle className="text-amber-600 flex-shrink-0" size={20} />
            <div>
              <p className="font-medium text-amber-800">Increase roll call votes on financial items</p>
              <p className="text-sm text-amber-700 mt-1">
                Currently 60% of financial motions use roll call votes. MTI standards recommend 100% for amounts over $5,000.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3 p-4 bg-blue-50 rounded-lg border border-blue-200">
            <TrendingUp className="text-blue-600 flex-shrink-0" size={20} />
            <div>
              <p className="font-medium text-blue-800">Document budget variance explanations</p>
              <p className="text-sm text-blue-700 mt-1">
                Adding explanations for variances greater than 10% would improve transparency score.
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  )
}
