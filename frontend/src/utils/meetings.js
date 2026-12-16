// Meeting addresses use the date, because database IDs can change in a rebuild:
// /meetings/2026-12-08, or /meetings/2026-09-22-special
export function meetingKey({ meeting_date, meeting_type }) {
  return meeting_type === 'regular' ? meeting_date : `${meeting_date}-${meeting_type}`
}

export function meetingPath(meeting) {
  return `/meetings/${meetingKey(meeting)}`
}

// "2026-12-08" -> "December 8, 2026"
export function longDate(isoDate) {
  return new Date(`${isoDate}T00:00`).toLocaleDateString('en-US', { dateStyle: 'long' })
}

// Combines the named votes of a motion with the totals given for votes without names
export function tally(motion) {
  const named = (value) => motion.votes.filter((v) => v.vote === value).map((v) => v.name)
  const yes = named('yes')
  const no = named('no')
  const hasNames = motion.votes.length > 0
  const yesCount = hasNames ? yes.length : motion.yes_count
  const noCount = hasNames ? no.length : motion.no_count
  const counted = yesCount != null && noCount != null
  return {
    yes, no, absent: named('absent'), abstain: named('abstain'),
    hasNames, counted, yesCount, noCount,
    split: counted && yesCount > 0 && noCount > 0,
    contradicts: counted && ['passed', 'failed'].includes(motion.outcome)
      && (yesCount > noCount) !== (motion.outcome === 'passed'),
  }
}
