import { Link } from 'react-router-dom'
import { Calendar, FileText } from 'lucide-react'
import Card from '../components/Card'
import { useDashboard } from '../hooks/useApi'
import { longDate, meetingPath } from '../utils/meetings'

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

  if (dashLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!dashboard) {
    return <p className="text-center text-slate-500 py-16">Could not load township data.</p>
  }

  const stats = dashboard

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">
          {stats.township_name || 'Township'}
        </h2>
        <p className="text-slate-500 mt-1">
          Board meetings, motions and votes, taken from the published minutes
        </p>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-2 gap-4">
        <StatCard
          icon={Calendar}
          label="Meetings Tracked"
          value={stats.total_meetings}
          subtext="Meetings with minutes loaded"
        />
        <StatCard
          icon={FileText}
          label="Motions Recorded"
          value={stats.total_motions}
          subtext="From those minutes"
        />
      </div>

      {/* Recent Meetings */}
      <Card title="Recent Meetings">
        <div className="space-y-3">
          {stats.recent_meetings.length > 0 ? (
            stats.recent_meetings.map((meeting) => (
              <Link
                key={meeting.id}
                to={meetingPath(meeting)}
                className="flex items-center justify-between p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors"
              >
                <div>
                  <p className="font-medium text-slate-800 capitalize">
                    {meeting.meeting_type} Board Meeting
                  </p>
                  <p className="text-sm text-slate-500">{longDate(meeting.meeting_date)}</p>
                </div>
                <span className="text-xs bg-primary-100 text-primary-700 px-2 py-1 rounded">
                  {meeting.pdf_source}
                </span>
              </Link>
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
