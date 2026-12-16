import { Trophy } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell
} from 'recharts'
import Card from '../components/Card'
import { useComparison } from '../hooks/useApi'

function RankingTable({ data }) {
  const sorted = [...data].sort((a, b) => b.overall - a.overall)

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200">
            <th className="text-left p-3 text-slate-600">Rank</th>
            <th className="text-left p-3 text-slate-600">Township</th>
            <th className="text-center p-3 text-slate-600">Overall</th>
            <th className="text-center p-3 text-slate-600">Financial</th>
            <th className="text-center p-3 text-slate-600">Meeting</th>
            <th className="text-center p-3 text-slate-600">Responsive</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((township, index) => (
            <tr
              key={township.name}
              className={`border-b border-slate-100 ${
                township.isPrimary ? 'bg-primary-50' : ''
              }`}
            >
              <td className="p-3">
                <div className="flex items-center gap-2">
                  {index === 0 && <Trophy className="text-amber-500" size={16} />}
                  <span className="font-medium">{index + 1}</span>
                </div>
              </td>
              <td className="p-3">
                <span className={township.isPrimary ? 'font-bold text-primary-700' : ''}>
                  {township.name}
                </span>
                {township.isPrimary && (
                  <span className="ml-2 text-xs bg-primary-100 text-primary-700 px-2 py-0.5 rounded">
                    You
                  </span>
                )}
              </td>
              <td className="p-3 text-center">
                <span className={`font-bold ${
                  township.overall >= 80 ? 'text-green-600' :
                  township.overall >= 60 ? 'text-amber-600' : 'text-red-600'
                }`}>
                  {township.overall}
                </span>
              </td>
              <td className="p-3 text-center">{township.financial}</td>
              <td className="p-3 text-center">{township.meeting}</td>
              <td className="p-3 text-center">{township.responsiveness}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function Comparison() {
  const { data: comparison, loading } = useComparison()

  const townships = (comparison || []).map(t => ({
    name: t.name,
    county: t.county,
    overall: t.overall_score || 0,
    financial: t.financial_score || 0,
    meeting: t.meeting_score || 0,
    responsiveness: t.responsiveness_score || 0,
    isPrimary: t.is_primary,
  }))

  if (loading) {
    return <p className="text-center text-slate-500 py-16">Loading...</p>
  }

  // A comparison needs at least two townships with real scores
  if (townships.length < 2) {
    return <p className="text-center text-slate-500 py-16">No peer township data yet.</p>
  }

  // Bar chart comparison
  const barData = townships.map(t => ({
    name: t.name.replace(' Township', ''),
    score: t.overall,
    fill: t.isPrimary ? '#3b82f6' : '#94a3b8',
  }))

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Peer Comparison</h2>
        <p className="text-slate-500 mt-1">
          Compare Flushing Township with peer municipalities
        </p>
      </div>

      {/* Overall Score Comparison */}
      <Card title="Genesee County Township Rankings">
        <div className="mb-6">
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={barData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" domain={[0, 100]} stroke="#64748b" fontSize={12} />
              <YAxis dataKey="name" type="category" stroke="#64748b" fontSize={12} width={120} />
              <Tooltip />
              <Bar dataKey="score" radius={[0, 4, 4, 0]}>
                {barData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* Full Rankings Table */}
      <Card title="Detailed Rankings">
        <RankingTable data={townships} />
      </Card>
    </div>
  )
}
