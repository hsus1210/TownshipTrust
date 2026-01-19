import { Trophy, TrendingUp, TrendingDown, Minus } from 'lucide-react'
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  Radar, ResponsiveContainer, Legend, BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Cell
} from 'recharts'
import Card from '../components/Card'
import { useComparison } from '../hooks/useApi'

// Sample peer township data (would come from database)
const PEER_DATA = [
  {
    name: 'Flushing Township',
    county: 'Genesee',
    overall: 78,
    financial: 75,
    meeting: 82,
    responsiveness: 76,
    isPrimary: true,
  },
  {
    name: 'Grand Blanc Township',
    county: 'Genesee',
    overall: 72,
    financial: 70,
    meeting: 75,
    responsiveness: 71,
    isPrimary: false,
  },
  {
    name: 'Mundy Township',
    county: 'Genesee',
    overall: 68,
    financial: 65,
    meeting: 72,
    responsiveness: 67,
    isPrimary: false,
  },
  {
    name: 'Mt. Morris Township',
    county: 'Genesee',
    overall: 65,
    financial: 62,
    meeting: 68,
    responsiveness: 65,
    isPrimary: false,
  },
  {
    name: 'Flint Township',
    county: 'Genesee',
    overall: 70,
    financial: 68,
    meeting: 73,
    responsiveness: 69,
    isPrimary: false,
  },
]

// Benchmarks
const BENCHMARKS = {
  state_avg: { overall: 62, financial: 58, meeting: 65, responsiveness: 63 },
  county_avg: { overall: 68, financial: 65, meeting: 71, responsiveness: 68 },
  best_practice: { overall: 90, financial: 90, meeting: 90, responsiveness: 90 },
}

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

function ComparisonIndicator({ value, benchmark, label }) {
  const diff = value - benchmark
  const Icon = diff > 0 ? TrendingUp : diff < 0 ? TrendingDown : Minus
  const color = diff > 0 ? 'text-green-600' : diff < 0 ? 'text-red-600' : 'text-slate-600'

  return (
    <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
      <span className="text-slate-600">{label}</span>
      <div className="flex items-center gap-2">
        <Icon className={color} size={16} />
        <span className={`font-medium ${color}`}>
          {diff > 0 ? '+' : ''}{diff.toFixed(0)}
        </span>
      </div>
    </div>
  )
}

export default function Comparison() {
  const { data: comparison, loading } = useComparison()

  // Use API data if available, otherwise use sample data
  const townships = comparison && comparison.length > 0
    ? comparison.map(t => ({
        name: t.name,
        county: t.county,
        overall: t.overall_score || 0,
        financial: t.financial_score || 0,
        meeting: t.meeting_score || 0,
        responsiveness: t.responsiveness_score || 0,
        isPrimary: t.is_primary,
      }))
    : PEER_DATA

  const primary = townships.find(t => t.isPrimary) || townships[0]

  // Radar chart data
  const radarData = [
    { dimension: 'Financial', Flushing: primary.financial, StateAvg: BENCHMARKS.state_avg.financial, BestPractice: BENCHMARKS.best_practice.financial },
    { dimension: 'Meeting', Flushing: primary.meeting, StateAvg: BENCHMARKS.state_avg.meeting, BestPractice: BENCHMARKS.best_practice.meeting },
    { dimension: 'Responsiveness', Flushing: primary.responsiveness, StateAvg: BENCHMARKS.state_avg.responsiveness, BestPractice: BENCHMARKS.best_practice.responsiveness },
  ]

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
          Compare Flushing Township with peer municipalities and benchmarks
        </p>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Radar Chart */}
        <Card title="Dimension Comparison" className="col-span-2">
          <ResponsiveContainer width="100%" height={350}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#e2e8f0" />
              <PolarAngleAxis dataKey="dimension" tick={{ fill: '#64748b', fontSize: 12 }} />
              <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 10 }} />
              <Radar
                name="Flushing Township"
                dataKey="Flushing"
                stroke="#3b82f6"
                fill="#3b82f6"
                fillOpacity={0.5}
              />
              <Radar
                name="State Average"
                dataKey="StateAvg"
                stroke="#94a3b8"
                fill="#94a3b8"
                fillOpacity={0.2}
              />
              <Radar
                name="Best Practice"
                dataKey="BestPractice"
                stroke="#10b981"
                fill="none"
                strokeDasharray="5 5"
              />
              <Legend />
            </RadarChart>
          </ResponsiveContainer>
        </Card>

        {/* Benchmark Comparison */}
        <Card title="vs. Benchmarks">
          <div className="space-y-3">
            <p className="text-sm text-slate-500 mb-4">Difference from state average</p>
            <ComparisonIndicator
              value={primary.overall}
              benchmark={BENCHMARKS.state_avg.overall}
              label="Overall"
            />
            <ComparisonIndicator
              value={primary.financial}
              benchmark={BENCHMARKS.state_avg.financial}
              label="Financial"
            />
            <ComparisonIndicator
              value={primary.meeting}
              benchmark={BENCHMARKS.state_avg.meeting}
              label="Meeting"
            />
            <ComparisonIndicator
              value={primary.responsiveness}
              benchmark={BENCHMARKS.state_avg.responsiveness}
              label="Responsiveness"
            />
          </div>

          <div className="mt-6 pt-4 border-t border-slate-200">
            <p className="text-sm text-slate-500 mb-2">Benchmarks</p>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-600">State Average</span>
                <span className="font-medium">{BENCHMARKS.state_avg.overall}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">County Average</span>
                <span className="font-medium">{BENCHMARKS.county_avg.overall}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Best Practice</span>
                <span className="font-medium text-green-600">{BENCHMARKS.best_practice.overall}</span>
              </div>
            </div>
          </div>
        </Card>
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

      {/* Data Sources */}
      <Card title="Data Sources">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div className="p-4 bg-slate-50 rounded-lg">
            <p className="font-medium text-slate-800">Peer Township Data</p>
            <p className="text-slate-500 mt-1">
              Genesee County township websites, meeting minutes, and budget documents
            </p>
          </div>
          <div className="p-4 bg-slate-50 rounded-lg">
            <p className="font-medium text-slate-800">State Benchmarks</p>
            <p className="text-slate-500 mt-1">
              Michigan Treasury LocalGov Document Search, State F-65 financial reports
            </p>
          </div>
        </div>
      </Card>
    </div>
  )
}
