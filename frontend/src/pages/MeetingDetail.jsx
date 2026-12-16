import { Link, useParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, ChevronLeft, ChevronRight, FileText } from 'lucide-react'
import Card from '../components/Card'
import { useMeetingDetails, useMeetings } from '../hooks/useApi'
import { longDate, meetingKey, meetingPath, tally } from '../utils/meetings'

const OUTCOMES = {
  passed: ['Passed', 'bg-green-100 text-green-800'],
  failed: ['Failed', 'bg-red-100 text-red-800'],
  tabled: ['Tabled', 'bg-amber-100 text-amber-800'],
  withdrawn: ['Withdrawn', 'bg-slate-200 text-slate-700'],
  superseded: ['Replaced by an amended motion', 'bg-slate-200 text-slate-700'],
  unknown: ['No outcome recorded', 'bg-amber-100 text-amber-800'],
}

const surname = (name) => name.split(' ').pop()

function Spinner() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
    </div>
  )
}

function Message({ children }) {
  return (
    <div className="text-center py-16 space-y-3">
      <p className="text-slate-500">{children}</p>
      <Link to="/meetings" className="text-primary-700 hover:underline">All meetings</Link>
    </div>
  )
}

function Note({ children }) {
  return (
    <p className="flex items-start gap-2 text-sm text-amber-800 mt-2">
      <AlertTriangle className="shrink-0 mt-0.5" size={16} aria-hidden="true" />
      {children}
    </p>
  )
}

function VoteRow({ label, names, className }) {
  if (names.length === 0) return null
  return (
    <div className="flex gap-3">
      <dt className="w-24 shrink-0 py-0.5 text-slate-500">{label} ({names.length})</dt>
      <dd className="flex flex-wrap gap-1.5">
        {names.map(surname).sort().map((name) => (
          <span key={name} className={`px-2 py-0.5 rounded ${className}`}>{name}</span>
        ))}
      </dd>
    </div>
  )
}

function Motion({ motion, members }) {
  const vote = tally(motion)
  const [label, badge] = OUTCOMES[motion.outcome] || [motion.outcome, OUTCOMES.withdrawn[1]]
  const listed = motion.votes.map((v) => v.name)
  const unlisted = vote.hasNames ? members.filter((name) => !listed.includes(name)) : []

  return (
    <li className="py-5 first:pt-0 last:pb-0">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-medium text-slate-800 break-words first-letter:uppercase">{motion.description}</p>
          <p className="text-sm text-slate-500 mt-1">
            Moved by {surname(motion.mover_name)}, supported by {surname(motion.seconder_name)}
            {motion.financial_amount != null && (
              <> · ${motion.financial_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}</>
            )}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {vote.counted && (
            <span className={`text-sm tabular-nums ${vote.split ? 'font-semibold text-slate-800' : 'text-slate-500'}`}>
              {vote.yesCount}–{vote.noCount}
            </span>
          )}
          <span className={`text-xs font-medium px-2 py-1 rounded ${badge}`}>{label}</span>
        </div>
      </div>

      {vote.hasNames ? (
        <dl className="text-sm mt-3 space-y-1.5">
          <VoteRow label="Yes" names={vote.yes} className="bg-green-50 text-green-800" />
          <VoteRow label="No" names={vote.no} className="bg-red-50 text-red-800" />
          <VoteRow label="Abstained" names={vote.abstain} className="bg-slate-100 text-slate-700" />
          <VoteRow label="Absent" names={vote.absent} className="bg-slate-100 text-slate-500" />
        </dl>
      ) : (
        <p className="text-sm text-slate-500 mt-3">
          {vote.split
            ? `${vote.yesCount} yes, ${vote.noCount} no. The minutes don't say who voted which way.`
            : vote.counted
              ? `${vote.yesCount} yes, ${vote.noCount} no. The minutes give only the totals.`
              : 'No individual votes recorded.'}
        </p>
      )}

      {vote.contradicts && (
        <Note>
          The minutes say this motion {motion.outcome}, but they list {vote.yesCount} yes and {vote.noCount} no.
        </Note>
      )}
      {unlisted.length > 0 && (
        <Note>Missing from the roll call in the minutes: {unlisted.map(surname).join(', ')}.</Note>
      )}
    </li>
  )
}

function Details({ id }) {
  const { data, loading } = useMeetingDetails(id)

  if (loading) return <Spinner />
  if (!data) return <Message>Could not load this meeting.</Message>

  const { meeting, attendance, motions } = data
  const splits = motions.filter((m) => tally(m).split).length
  const draft = meeting.pdf_source?.toLowerCase().includes('draft')

  return (
    <>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-800">{longDate(meeting.meeting_date)}</h2>
          <p className="text-slate-500 mt-1">
            <span className="capitalize">{meeting.meeting_type}</span> Board Meeting
            {meeting.start_time && <>, {meeting.start_time}</>}
            {meeting.end_time && <> to {meeting.end_time}</>}
          </p>
          <p className="text-slate-500">
            {motions.length} {motions.length === 1 ? 'motion' : 'motions'},{' '}
            {splits === 0 ? 'no split votes' : `${splits} split ${splits === 1 ? 'vote' : 'votes'}`}
          </p>
        </div>
        {meeting.pdf_available && (
          <a
            href={`/api/meetings/${meeting.id}/pdf`}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-2 shrink-0 px-4 py-2 rounded-lg bg-primary-600 text-white hover:bg-primary-700"
          >
            <FileText size={18} aria-hidden="true" />
            Read the minutes (PDF)
          </a>
        )}
      </div>

      {draft && <Note>These are draft minutes. The Board may still correct them.</Note>}

      <Card title="Attendance">
        <ul className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
          {attendance.map((member) => (
            <li key={member.id} className="flex justify-between gap-3">
              <span className="text-slate-800">
                {member.name} <span className="text-slate-500 capitalize">({member.role})</span>
              </span>
              <span className={member.status === 'absent' ? 'font-medium text-red-700' : 'text-slate-500'}>
                {member.status === 'absent' ? 'Absent'
                  : member.arrival_time ? `Arrived ${member.arrival_time}` : 'Present'}
              </span>
            </li>
          ))}
        </ul>
      </Card>

      <Card title="Motions">
        {motions.length > 0 ? (
          <ol className="divide-y divide-slate-200">
            {motions.map((motion) => (
              <Motion key={motion.id} motion={motion} members={attendance.map((a) => a.name)} />
            ))}
          </ol>
        ) : (
          <p className="text-slate-500">No motions were found in these minutes.</p>
        )}
      </Card>

      <p className="text-sm text-slate-500">
        These records are read from the PDF automatically and can contain mistakes. The minutes are the official record.
      </p>
    </>
  )
}

export default function MeetingDetail() {
  const { key } = useParams()
  const { data: meetings, loading } = useMeetings(1, 1000)

  if (loading) return <Spinner />
  if (!meetings) return <Message>Could not load township data.</Message>

  // Newest first
  const index = meetings.findIndex((meeting) => meetingKey(meeting) === key)
  if (index === -1) return <Message>There is no meeting on file at this address.</Message>
  const newer = meetings[index - 1]
  const older = meetings[index + 1]

  return (
    <div className="space-y-6 max-w-4xl">
      <nav className="flex items-center justify-between text-sm text-primary-700" aria-label="Meetings">
        <Link to="/meetings" className="flex items-center gap-1 hover:underline">
          <ArrowLeft size={16} aria-hidden="true" /> All meetings
        </Link>
        <span className="flex items-center gap-6">
          {older && (
            <Link to={meetingPath(older)} className="flex items-center gap-1 hover:underline">
              <ChevronLeft size={16} aria-hidden="true" /> {longDate(older.meeting_date)}
            </Link>
          )}
          {newer && (
            <Link to={meetingPath(newer)} className="flex items-center gap-1 hover:underline">
              {longDate(newer.meeting_date)} <ChevronRight size={16} aria-hidden="true" />
            </Link>
          )}
        </span>
      </nav>
      <Details key={meetings[index].id} id={meetings[index].id} />
    </div>
  )
}
