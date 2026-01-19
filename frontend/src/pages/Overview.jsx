import { Calendar, FileText, Users, CheckCircle } from 'lucide-react'
import Card from '../components/Card'
import TrustGauge from '../components/TrustGauge'
import ScoreTrend from '../components/ScoreTrend'
import { useDashboard, useTrustScores } from '../hooks/useApi'

function StatCard({ icon: Icon, label, value, subtext }) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500">{label}</p>
          <p className="text-2xl font-bold text-slate-800 mt-1">{value}</p>
          {subtext && <p className="text-xs text-slate-400 mt-1">{subtext}</p>}
        </div>
        <div className="p-3 bg-primary-100 rounded-lg">
          <Icon className="text-primary-600" size={24} />
        </div>
      </div>
    </div>
  )
}

export default function Overview() {
  const { data: dashboard, loading: dashLoading } = useDashboard()
  const { data: scores, loading: scoresLoading } = useTrustScores()

  if (dashLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  const stats = dashboard || {
    overall_score: 0,
    financial_score: 0,
    meeting_score: 0,
    responsiveness_score: 0,
    total_meetings: 0,
    total_motions: 0,
    total_issues: 0,
    issues_resolved: 0,
    recent_meetings: [],
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">
          {stats.township_name || 'Township'} Trust Dashboard
        </h2>
        <p className="text-slate-500 mt-1">
          Transparency and accountability metrics
        </p>
      </div>

      {/* Trust Score Gauges */}
      <Card title="Trust Scores">
        <div className="grid grid-cols-4 gap-8">
          <TrustGauge score={stats.overall_score} label="Overall Trust" size="large" />
          <TrustGauge score={stats.financial_score} label="Financial (30%)" size="medium" />
          <TrustGauge score={stats.meeting_score} label="Meetings (40%)" size="medium" />
          <TrustGauge score={stats.responsiveness_score} label="Responsiveness (30%)" size="medium" />
        </div>
      </Card>

      {/* Quick Stats */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard
          icon={Calendar}
          label="Meetings Tracked"
          value={stats.total_meetings}
          subtext="2025 meetings"
        />
        <StatCard
          icon={FileText}
          label="Motions Recorded"
          value={stats.total_motions}
          subtext="With vote records"
        />
        <StatCard
          icon={Users}
          label="Citizen Issues"
          value={stats.total_issues}
          subtext="Tracked concerns"
        />
        <StatCard
          icon={CheckCircle}
          label="Issues Resolved"
          value={stats.issues_resolved}
          subtext={stats.total_issues > 0
            ? `${Math.round((stats.issues_resolved / stats.total_issues) * 100)}% resolution rate`
            : 'N/A'
          }
        />
      </div>

      {/* Score Trend */}
      <Card title="Trust Score Trend">
        {scoresLoading ? (
          <div className="h-64 flex items-center justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        ) : (
          <ScoreTrend data={scores || []} />
        )}
      </Card>

      {/* Recent Meetings */}
      <Card title="Recent Meetings">
        <div className="space-y-3">
          {stats.recent_meetings.length > 0 ? (
            stats.recent_meetings.map((meeting) => (
              <div
                key={meeting.id}
                className="flex items-center justify-between p-3 bg-slate-50 rounded-lg"
              >
                <div>
                  <p className="font-medium text-slate-800 capitalize">
                    {meeting.meeting_type} Board Meeting
                  </p>
                  <p className="text-sm text-slate-500">{meeting.meeting_date}</p>
                </div>
                <span className="text-xs bg-primary-100 text-primary-700 px-2 py-1 rounded">
                  {meeting.pdf_source}
                </span>
              </div>
            ))
          ) : (
            <p className="text-slate-500 text-center py-4">
              No meetings recorded yet. Process PDFs to populate data.
            </p>
          )}
        </div>
      </Card>
    </div>
  )
}
