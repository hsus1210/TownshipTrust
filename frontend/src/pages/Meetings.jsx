import { Calendar } from 'lucide-react'
import Card from '../components/Card'
import TrustGauge from '../components/TrustGauge'
import { useDashboard, useMeetings } from '../hooks/useApi'

function MeetingsList({ meetings }) {
  if (!meetings || meetings.length === 0) {
    return (
      <p className="text-center text-slate-500 py-8">
        No meetings recorded yet
      </p>
    )
  }

  return (
    <div className="space-y-3">
      {meetings.map((meeting) => (
        <div
          key={meeting.id}
          className="flex items-center justify-between p-4 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors"
        >
          <div className="flex items-center gap-4">
            <div className="p-2 bg-primary-100 rounded-lg">
              <Calendar className="text-primary-600" size={20} />
            </div>
            <div>
              <p className="font-medium text-slate-800 capitalize">
                {meeting.meeting_type} Board Meeting
              </p>
              <p className="text-sm text-slate-500">
                {meeting.meeting_date} {meeting.start_time && `at ${meeting.start_time}`}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {!!meeting.quorum_present && (
              <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded">
                Quorum
              </span>
            )}
            <span className="text-xs bg-slate-200 text-slate-600 px-2 py-1 rounded">
              {meeting.pdf_source}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}

export default function Meetings() {
  const { data: dashboard, loading } = useDashboard()
  const { data: meetings } = useMeetings()

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!dashboard) {
    return <p className="text-center text-slate-500 py-16">Could not load township data.</p>
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Meeting Transparency</h2>
        <p className="text-slate-500 mt-1">
          Meeting records and their source documents
        </p>
      </div>

      {/* Main Score */}
      <Card title="Meeting Score">
        <div className="flex flex-col items-center py-4">
          <TrustGauge
            score={dashboard?.meeting_score || 0}
            label="Meeting Transparency"
            size="large"
          />
          <p className="text-sm text-slate-500 mt-4 text-center">
            Weight: 35% of overall trust score
          </p>
        </div>
      </Card>

      {/* Meeting List */}
      <Card title="Meeting Records">
        <MeetingsList meetings={meetings} />
      </Card>
    </div>
  )
}
