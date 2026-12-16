import { MessageSquare, Clock, CheckCircle, AlertTriangle } from 'lucide-react'
import {
  Tooltip, ResponsiveContainer, FunnelChart, Funnel, LabelList, Cell
} from 'recharts'
import Card from '../components/Card'
import { useDashboard, useIssues } from '../hooks/useApi'

function IssueFunnel({ data }) {
  const funnelData = [
    { name: 'Reported', value: data.total || 0, fill: '#3b82f6' },
    { name: 'In Progress', value: data.inProgress || 0, fill: '#f59e0b' },
    { name: 'Resolved', value: data.resolved || 0, fill: '#10b981' },
  ]

  return (
    <ResponsiveContainer width="100%" height={250}>
      <FunnelChart>
        <Tooltip />
        <Funnel
          dataKey="value"
          data={funnelData}
          isAnimationActive
        >
          <LabelList position="right" fill="#000" stroke="none" dataKey="name" />
          {funnelData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={entry.fill} />
          ))}
        </Funnel>
      </FunnelChart>
    </ResponsiveContainer>
  )
}

function IssuesList({ issues }) {
  if (!issues || issues.length === 0) {
    return (
      <div className="text-center py-8 text-slate-500">
        <MessageSquare className="mx-auto mb-2 text-slate-400" size={32} />
        <p>No citizen issues tracked yet</p>
        <p className="text-sm mt-1">Issues from public comments will appear here</p>
      </div>
    )
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'resolved': return 'bg-green-100 text-green-700'
      case 'in_progress': return 'bg-amber-100 text-amber-700'
      default: return 'bg-slate-100 text-slate-700'
    }
  }

  const getPriorityIcon = (priority) => {
    if (priority === 'high' || priority === 'urgent') {
      return <AlertTriangle className="text-red-500" size={16} />
    }
    return null
  }

  return (
    <div className="space-y-3">
      {issues.slice(0, 10).map((issue) => (
        <div key={issue.id} className="p-4 bg-slate-50 rounded-lg">
          <div className="flex items-start justify-between">
            <div className="flex items-start gap-2">
              {getPriorityIcon(issue.priority)}
              <div>
                <p className="font-medium text-slate-800">{issue.description}</p>
                <p className="text-sm text-slate-500 mt-1">
                  {issue.category} - Opened {issue.opened_date}
                </p>
              </div>
            </div>
            <span className={`text-xs px-2 py-1 rounded ${getStatusColor(issue.status)}`}>
              {issue.status.replace('_', ' ')}
            </span>
          </div>
          {issue.resolution_notes && (
            <p className="text-sm text-slate-600 mt-2 pl-6 border-l-2 border-slate-200">
              {issue.resolution_notes}
            </p>
          )}
        </div>
      ))}
    </div>
  )
}

export default function Engagement() {
  const { data: dashboard, loading } = useDashboard()
  const { data: issues } = useIssues()

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  const stats = {
    total: dashboard?.total_issues || 0,
    resolved: dashboard?.issues_resolved || 0,
    inProgress: (dashboard?.total_issues || 0) - (dashboard?.issues_resolved || 0),
  }

  const resolutionRate = stats.total > 0 ? Math.round((stats.resolved / stats.total) * 100) : 0

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Citizen Engagement</h2>
        <p className="text-slate-500 mt-1">
          Issue tracking and resolution
        </p>
      </div>

      <div className="grid grid-cols-4 gap-4">
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-blue-100 rounded-lg">
              <MessageSquare className="text-blue-600" size={24} />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-800">{stats.total}</p>
              <p className="text-sm text-slate-500">Total Issues</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-amber-100 rounded-lg">
              <Clock className="text-amber-600" size={24} />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-800">{stats.inProgress}</p>
              <p className="text-sm text-slate-500">In Progress</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-green-100 rounded-lg">
              <CheckCircle className="text-green-600" size={24} />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-800">{stats.resolved}</p>
              <p className="text-sm text-slate-500">Resolved</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-purple-100 rounded-lg">
              <CheckCircle className="text-purple-600" size={24} />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-800">{resolutionRate}%</p>
              <p className="text-sm text-slate-500">Resolution Rate</p>
            </div>
          </div>
        </div>
      </div>

      <Card title="Issue Resolution Funnel">
        <IssueFunnel data={stats} />
      </Card>

      {/* Issues List */}
      <Card title="Tracked Issues">
        <IssuesList issues={issues} />
      </Card>
    </div>
  )
}
