import { useState } from 'react'
import { Calendar, Users, Vote, Clock } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell
} from 'recharts'
import Card from '../components/Card'
import TrustGauge from '../components/TrustGauge'
import { useDashboard, useMeetings, useOfficials, useScoreBreakdown } from '../hooks/useApi'

function AttendanceHeatmap({ officials, meetings }) {
  // Simplified heatmap - would show attendance patterns
  if (!officials || !meetings) {
    return <p className="text-slate-500">Loading attendance data...</p>
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr>
            <th className="text-left p-2 text-slate-600">Official</th>
            <th className="text-left p-2 text-slate-600">Role</th>
            <th className="text-center p-2 text-slate-600">Attendance</th>
          </tr>
        </thead>
        <tbody>
          {officials.map((official) => (
            <tr key={official.id} className="border-t border-slate-100">
              <td className="p-2 font-medium text-slate-800">{official.name}</td>
              <td className="p-2 text-slate-500 capitalize">{official.role}</td>
              <td className="p-2 text-center">
                <span className="px-2 py-1 bg-green-100 text-green-700 rounded text-xs">
                  100%
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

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
            {meeting.quorum_present && (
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
  const { data: officials } = useOfficials()
  const { data: scoreData } = useScoreBreakdown()

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  // Get score breakdown from API or use defaults
  const scoreBreakdown = scoreData?.meetings?.components || {
    agenda_notice: 50,
    completeness: 50,
    vote_recording: 50,
    public_comment: 50,
  }

  // Motion categories for chart
  const motionCategories = [
    { category: 'Financial', count: 12, color: '#10b981' },
    { category: 'Administrative', count: 8, color: '#3b82f6' },
    { category: 'Infrastructure', count: 5, color: '#f59e0b' },
    { category: 'Planning', count: 3, color: '#8b5cf6' },
    { category: 'Procedural', count: 15, color: '#64748b' },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Meeting Transparency</h2>
        <p className="text-slate-500 mt-1">
          Attendance, voting patterns, and meeting documentation
        </p>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Main Score */}
        <Card title="Meeting Score" className="col-span-1">
          <div className="flex flex-col items-center py-4">
            <TrustGauge
              score={dashboard?.meeting_score || 0}
              label="Meeting Transparency"
              size="large"
            />
            <p className="text-sm text-slate-500 mt-4 text-center">
              Weight: 40% of overall trust score
            </p>
          </div>
        </Card>

        {/* Score Breakdown */}
        <Card title="Score Components" className="col-span-2">
          <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Clock size={16} className="text-slate-500" />
                  <span className="text-slate-600">Agenda Notice</span>
                </div>
                <span className="font-bold text-green-600">{scoreBreakdown.agenda_notice}</span>
              </div>
              <p className="text-xs text-slate-400 mt-1">Posted 5+ days in advance</p>
            </div>
            <div className="p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Users size={16} className="text-slate-500" />
                  <span className="text-slate-600">Minutes Completeness</span>
                </div>
                <span className="font-bold text-green-600">{scoreBreakdown.completeness}</span>
              </div>
              <p className="text-xs text-slate-400 mt-1">All elements present</p>
            </div>
            <div className="p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Vote size={16} className="text-slate-500" />
                  <span className="text-slate-600">Vote Recording</span>
                </div>
                <span className="font-bold text-green-600">{scoreBreakdown.vote_recording}</span>
              </div>
              <p className="text-xs text-slate-400 mt-1">Roll call votes documented</p>
            </div>
            <div className="p-4 bg-slate-50 rounded-lg">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Users size={16} className="text-slate-500" />
                  <span className="text-slate-600">Public Comment</span>
                </div>
                <span className="font-bold text-green-600">{scoreBreakdown.public_comment}</span>
              </div>
              <p className="text-xs text-slate-400 mt-1">Comment periods held</p>
            </div>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-2 gap-6">
        {/* Motion Categories */}
        <Card title="Motions by Category">
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={motionCategories} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" stroke="#64748b" fontSize={12} />
              <YAxis dataKey="category" type="category" stroke="#64748b" fontSize={12} width={100} />
              <Tooltip />
              <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                {motionCategories.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* Attendance */}
        <Card title="Board Member Attendance">
          <AttendanceHeatmap officials={officials} meetings={meetings} />
        </Card>
      </div>

      {/* Meeting List */}
      <Card title="Meeting Records">
        <MeetingsList meetings={meetings} />
      </Card>
    </div>
  )
}
