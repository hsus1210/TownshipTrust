"""PDF extraction module for township meeting minutes."""

import re
import pdfplumber
from pathlib import Path
from datetime import datetime, date
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class Vote:
    """Individual vote in a roll call."""
    official_name: str
    vote: str  # 'yes', 'no', 'abstain', 'absent'


class NotMinutesError(ValueError):
    """The PDF is not a set of Board meeting minutes (agenda, packet, budget, ...)."""


@dataclass
class Motion:
    """A motion/resolution from a meeting."""
    motion_number: int
    description: str
    mover: Optional[str] = None
    seconder: Optional[str] = None
    outcome: str = "unknown"  # 'passed', 'failed', 'tabled', 'withdrawn', 'superseded', 'unknown'
    vote_type: str = "voice"  # 'roll_call', 'voice', 'unanimous', 'consent'
    votes: list = field(default_factory=list)
    # Totals, when the minutes give numbers instead of names ("AYES: 5")
    yes_count: Optional[int] = None
    no_count: Optional[int] = None
    financial_amount: Optional[float] = None
    category: Optional[str] = None
    motion_type: Optional[str] = None


@dataclass
class PublicComment:
    """Public comment period record."""
    comment_type: str  # 'general', 'public_hearing'
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    speaker_name: Optional[str] = None
    topic: Optional[str] = None
    summary: Optional[str] = None


@dataclass
class MeetingData:
    """Extracted meeting data."""
    meeting_type: str
    meeting_date: date
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    agenda_posted_date: Optional[date] = None
    location: Optional[str] = None
    attendance: dict = field(default_factory=dict)  # name -> 'present'/'absent'
    arrivals: dict = field(default_factory=dict)  # name -> time, for members who came late
    motions: list = field(default_factory=list)
    public_comments: list = field(default_factory=list)
    pdf_source: Optional[str] = None
    is_draft: bool = False
    warnings: list = field(default_factory=list)  # things a person should check


# "7:40 PM", "6:05P.M.", "7:14 P. M."
TIME = r'\d{1,2}:\d{2}\s*[AP]\.?\s*M\b\.?'
TITLE = r'(?:Trustee|Clerk|Treasurer|Supervisor)'


def clean_time(value: str) -> str:
    """Normalize a time to the form '7:40 PM', or '7:40' if AM or PM wasn't given."""
    digits, half = re.match(r'(\d{1,2}:\d{2})\s*([AP])?', value, re.IGNORECASE).groups()
    return f"{digits} {half.upper()}M" if half else digits


class MeetingMinutesExtractor:
    """Extract structured data from Flushing Township meeting minutes PDFs."""

    # Known officials (will be populated from database)
    OFFICIALS = {
        "Frederick R. Thorsby": ("supervisor", "Thorsby"),
        "Wendy D. Meinburg": ("clerk", "Meinburg"),
        "Terry A. Peck": ("treasurer", "Peck"),
        "William Bain": ("trustee", "Bain"),
        "Linda Minarik": ("trustee", "Minarik"),
        "Joshua Upleger": ("trustee", "Upleger"),
        "Andrew Eichorn": ("trustee", "Eichorn"),
        "Sharilynn K. Willette": ("trustee", "Willette"),
    }

    # Short name to full name mapping
    SHORT_NAMES = {
        "Thorsby": "Frederick R. Thorsby",
        "Meinburg": "Wendy D. Meinburg",
        "Peck": "Terry A. Peck",
        "Bain": "William Bain",
        "Bail": "William Bain",  # Typo in minutes
        "Minarik": "Linda Minarik",
        "Minark": "Linda Minarik",  # Common typo in minutes
        "Upleger": "Joshua Upleger",
        "Eichorn": "Andrew Eichorn",
        "Willette": "Sharilynn K. Willette",
        "Wilette": "Sharilynn K. Willette",  # Typo in minutes
    }
    _BY_SURNAME = {short.lower(): full for short, full in SHORT_NAMES.items()}
    # The minutes sometimes give only the office: "supported by Treasurer to approve"
    _BY_SURNAME.update({office: full for full, (office, _) in OFFICIALS.items() if office != "trustee"})

    MOTION_PATTERN = re.compile(
        rf"\b(?:{TITLE}\s+)?([A-Z][A-Z'-]+),?\s+(?:MOVED|MOTIONED),?\s+(?:supported|seconded)\s+by\s+"
        rf"(?:and\s+)?(?:{TITLE}\s+)*([A-Z][A-Z'-]+)\s+to\s+",
        re.IGNORECASE
    )

    # Occasionally written "NAME MOTIONED to ..., supported by NAME"
    MOTION_PATTERN_2 = re.compile(
        rf"\b(?:{TITLE}\s+)?([A-Z][A-Z'-]+),?\s+(?:MOVED|MOTIONED)\s+to\s+((?:(?!supported|seconded|MOTIONED).){{5,400}}?),?"
        rf"\s+(?:supported|seconded)\s+by\s+(?:{TITLE}\s+)?([A-Z][A-Z'-]+)",
        re.IGNORECASE | re.DOTALL
    )

    # A motion's wording ends where one of these starts a new line
    DESCRIPTION_END = re.compile(
        rf"\n(?=After\b|No (?:more|further|other|discussion)\b|There was\b|Discussion was\b|An explanation\b"
        rf"|[^\w\n]{{0,3}}(?:Some|Much|Little|Very little)\s+(?:more\s+)?discussion\b|ACTION\b|ALL IN FAVOR|(?:THE )?MOTION\b"
        rf"|ROLL CALL|AYES?\b|{TIME}\s+{TITLE}|[IVX]+\.\s|\d+\.\s|_{{3,}}"
        rf"|{TITLE}\s+\w+\s+(?:[\u2013-]|and\s+{TITLE}|asked|said|explained))"
        rf"|(?<=as presented\.)\s|(?<=as corrected\.)\s"
        rf"|(?<=\.)\s+(?={TITLE}\s+(?:\w+\s+){{1,2}}(?:interrupted|asked|said|explained)\b)",
        re.IGNORECASE
    )

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.text = ""
        self.pages = []
        self.warnings = []

    def person(self, name: str) -> str:
        """Full name for a surname as printed in the minutes, in any case."""
        surname = re.sub(rf'^{TITLE}\s+', '', name.strip(" .,;"), flags=re.IGNORECASE)
        full_name = self._BY_SURNAME.get(surname.lower())
        if full_name is None:
            self.warnings.append(f"Unknown name: {surname!r}")
            return surname.title()
        return full_name

    def people(self, text: str) -> list:
        """Full names from a list such as 'Peck, Bain, and Minarik.'"""
        text = " ".join(text.split()).strip(" .")
        if not text or re.fullmatch(r'non[ew]|n/?a|\d+', text, re.IGNORECASE):
            return []
        names = re.split(r'\s*,\s*(?:and\s+)?|\s+and\s+', text)
        return [self.person(name) for name in names if name.strip(" .")]

    def extract_text(self) -> str:
        """Extract all text from the PDF."""
        with pdfplumber.open(self.pdf_path) as pdf:
            self.pages = [page.extract_text() or "" for page in pdf.pages]
            self.text = "\n".join(self.pages)
        # Bullets from the Symbol and Wingdings fonts have no normal character code
        self.text = re.sub('[\uf000-\uf0ff]', '\u2022', self.text)
        # Page footers can fall in the middle of a motion or a roll call
        self.text = re.sub(
            r'^(?:.*\bBD (?:DRAFT )?MINUTES|bd of trustee.*)[ \t]*\n?', '', self.text,
            flags=re.IGNORECASE | re.MULTILINE
        )
        return self.text

    def check_is_minutes(self):
        """Agenda packets contain the previous meeting's minutes, so check the title."""
        heading = self.text[:700]
        if not re.search(r'BOARD\s+(?:OF\s+TRUSTEES\s+)?MEETING\s+MINUTES', heading, re.IGNORECASE):
            raise NotMinutesError("the first page is not titled Board Meeting Minutes")

    def parse_date(self, date_str: str) -> Optional[date]:
        """Parse various date formats."""
        date_str = date_str.strip()
        formats = [
            "%B %d, %Y",
            "%B %dTH, %Y",
            "%B %dth, %Y",
            "%B %dST, %Y",
            "%B %dND, %Y",
            "%B %dRD, %Y",
            "%m/%d/%Y",
            "%m-%d-%Y",
        ]
        # Remove ordinal suffixes
        date_str = re.sub(r'(\d+)(ST|ND|RD|TH)', r'\1', date_str, flags=re.IGNORECASE)

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        return None

    def extract_meeting_header(self) -> dict:
        """Extract meeting type, date, and time from header."""
        result = {
            "meeting_type": "regular",
            "meeting_date": None,
            "start_time": None,
        }

        # Match meeting type on the title only: the text mentions other meetings
        title = re.search(r'^(.*)\bMEETING\s+MINUTES', self.text, re.IGNORECASE | re.MULTILINE)
        for meeting_type in ("special", "budget", "emergency"):
            if title and meeting_type in title.group(1).lower():
                result["meeting_type"] = meeting_type

        # Extract date - pattern: "DATE JANUARY 14TH, 2025"
        date_match = re.search(
            r'^DATE:?\s+([A-Z]+\s+\d+(?:ST|ND|RD|TH)?,?\s+\d{4})',
            self.text,
            re.IGNORECASE | re.MULTILINE
        )
        if date_match:
            result["meeting_date"] = self.parse_date(date_match.group(1))

        # Extract time - pattern: "TIME: 6:00 P.M."
        time_match = re.search(rf'TIME:?\s*({TIME})', self.text, re.IGNORECASE)
        if time_match:
            result["start_time"] = clean_time(time_match.group(1))

        return result

    def extract_agenda_posted_date(self) -> Optional[date]:
        """Extract the date the agenda was posted."""
        match = re.search(
            r'DATE\s+AGENDA\s+POSTED:?\s*([A-Z]+\s+\d+(?:ST|ND|RD|TH)?,?\s+\d{4})',
            self.text,
            re.IGNORECASE
        )
        if match:
            return self.parse_date(match.group(1))
        return None

    def extract_attendance(self) -> tuple:
        """Extract opening roll call attendance, and arrival times of latecomers."""
        attendance, arrivals = {}, {}

        # The list can wrap, and can be followed by a sentence about other people
        present = re.search(
            r'^ROLL CALL:\s*(.+?)(?=\.\s|\n(?:MEMBERS|OTHER)|\n[IVX]+\.)',
            self.text, re.IGNORECASE | re.MULTILINE | re.DOTALL
        )
        if present:
            for name in self.people(present.group(1)):
                attendance[name] = "present"

        absent = re.search(r'MEMBERS\s+ABSENT:?[ \t]*([^\n]*)', self.text, re.IGNORECASE)
        if absent:
            for name in self.people(absent.group(1)):
                attendance[name] = "absent"

        for match in re.finditer(
            rf"({TIME})\s+{TITLE}\s+([A-Z'-]+)\s+(?:entered|arrived|joined)", self.text, re.IGNORECASE
        ):
            arrivals[self.person(match.group(2))] = clean_time(match.group(1))

        if not attendance:
            self.warnings.append("No roll call attendance found")
        return attendance, arrivals

    def extract_motions(self, members=()) -> list:
        """Extract all motions from the meeting.

        Each motion owns the text up to the next motion, so a voice vote can't
        pick up the roll call that belongs to the motion after it.
        """
        motions = []
        # (start, end, mover, seconder, wording if it comes before the seconder)
        matches = sorted(
            [(m.start(), m.end(), m[1], m[2], None) for m in self.MOTION_PATTERN.finditer(self.text)]
            + [(m.start(), m.end(), m[1], m[3], m[2]) for m in self.MOTION_PATTERN_2.finditer(self.text)]
        )

        headings = len(re.findall(r'\b(?:supported|seconded)\s+by\b', self.text, re.IGNORECASE))
        if headings != len(matches):
            self.warnings.append(
                f"Found {len(matches)} motions, but 'supported by' appears {headings} times")
        starts = [m.start() for m in re.finditer(
            rf"^{TITLE}\s+[A-Z'-]+,?\s+(?:MOVED|MOTIONED)\b", self.text, re.IGNORECASE | re.MULTILINE)]
        for start in set(starts) - {match[0] for match in matches}:
            line = self.text[start:].split("\n", 1)[0]
            self.warnings.append(f"Left out a motion with no supporter named: {line!r}")

        for number, (_, start, mover, seconder, wording) in enumerate(matches, start=1):
            end = matches[number][0] if number < len(matches) else len(self.text)
            section = self.text[start:end]

            if wording is None:
                wording = self.DESCRIPTION_END.split(section, maxsplit=1)[0]
            description = re.sub(r'\s+', ' ', wording).strip().rstrip('.')

            motion = Motion(
                motion_number=number,
                description=description,
                mover=self.person(mover),
                seconder=self.person(seconder),
                category=self.categorize_motion(description),
                motion_type=self.determine_motion_type(description),
            )
            if motion.motion_type != "consent":
                motion.financial_amount = self.extract_amount(wording)

            motion.votes = self.extract_roll_call_votes(section)
            motion.yes_count, motion.no_count = self.extract_totals(section)
            if motion.votes or re.search(r'ROLL CALL VOTE', section):
                motion.vote_type = "roll_call"
            motion.outcome = self.extract_outcome(section, motion)

            if motions and motions[-1].outcome == "unknown":
                if self.is_amendment(motions[-1], motion):
                    motions[-1].outcome = "superseded"
                elif motion.outcome == "passed" and re.match(r'table\b', description, re.IGNORECASE):
                    motions[-1].outcome = "tabled"

            motions.append(motion)

        for motion in motions:
            self.check_motion(motion, members)
        return motions

    @staticmethod
    def is_amendment(previous: Motion, motion: Motion) -> bool:
        """Whether a motion restates the one before it in amended form."""
        text = motion.description.lower()
        if re.match(r'amend (?:the )?previous\b', text):
            return True
        if not re.search(r'\bamend(?:ed|ing|ments?)?\b', text):
            return False
        words = set(re.findall(r'\w{4,}', previous.description.lower()))
        return len(words & set(re.findall(r'\w{4,}', text))) >= 0.8 * len(words)

    def extract_amount(self, wording: str) -> Optional[float]:
        """The motion's dollar amount, or None if the wording gives several."""
        money = r'\$\s*(\d[\d,]*(?:\.\d{2})?)|\b(\d{1,3}(?:,\d{3})+\.\d{2})\b'
        total = re.search(r'\bTOTAL\s+\$([\d,]+\.\d{2})[ \t]*$', wording, re.MULTILINE)
        if total:
            return float(total.group(1).replace(',', ''))
        # Rates such as "$50 a year per parcel" are not the cost of the motion
        wording = re.sub(r'\$[\d,.]+\s+(?:(?:a|per)\s+year\s+)?per\s+(?:parcel|hour|household|unit|square foot)'
                         r'|\$[\d,.]+\s+(?:a|per)\s+day', '', wording)
        amounts = {float((a or b).rstrip(',').replace(',', '')) for a, b in re.findall(money, wording)}
        return amounts.pop() if len(amounts) == 1 else None

    def extract_outcome(self, section: str, motion: Motion) -> str:
        """Outcome as stated in the minutes, or from the roll call if not stated."""
        stated = re.search(
            r'^(?:THE )?MOTION\s+(?:WAS\s+)?(NOT\s+CARRIED|CARRIED|PASSED|FAILED|DEFEATED)',
            section, re.IGNORECASE | re.MULTILINE
        )
        if stated:
            word = stated.group(1).upper()
            return "passed" if word in ("CARRIED", "PASSED") else "failed"
        if re.search(r'\bmotion\s+was\s+withdrawn\b|\bwithdraw\s+his\s+(?:previous\s+)?motion\b', section, re.IGNORECASE):
            return "withdrawn"
        if motion.votes:
            yes = sum(v.vote == "yes" for v in motion.votes)
            no = sum(v.vote == "no" for v in motion.votes)
            return "passed" if yes > no else "failed"
        # Minutes usually end with the motion to adjourn, with no result stated
        if re.match(r'adjourn\b', motion.description, re.IGNORECASE):
            return "passed"
        return "unknown"

    def extract_roll_call_votes(self, text: str) -> list:
        """Extract individual votes from one motion's section of the minutes."""
        votes = []
        for label, value in (("AYES?", "yes"), ("NAYS?", "no"),
                             ("ABSTAIN(?:ED|ING)?", "abstain"), ("ABSENT", "absent")):
            # A list that ends in a comma or "and" continues on the next line
            found = re.findall(rf'^{label}:?[ \t]*((?:[^\n]*(?:,|\band)[ \t]*\n(?!NAY|ABS|(?:THE )?MOTION))*[^\n]*)', text, re.MULTILINE)
            if len(found) > 1:
                self.warnings.append(f"More than one {value!r} list for a single motion")
            if found:
                votes.extend(Vote(name, value) for name in self.people(found[0]))
        return votes

    @staticmethod
    def extract_totals(section: str) -> tuple:
        """Yes and no totals from a vote recorded as numbers, such as 'AYES: 5'."""
        yes, no = (re.search(rf'^{label}:?[ \t]*(\d+|none)[ \t.]*$', section, re.IGNORECASE | re.MULTILINE)
                   for label in ("AYES?", "NAYS?"))
        if not (yes and no) or not (yes[1].isdigit() or no[1].isdigit()):
            return None, None
        return tuple(int(m[1]) if m[1].isdigit() else 0 for m in (yes, no))

    def check_motion(self, motion: Motion, members):
        """Record anything about a motion that doesn't add up."""
        where = f"Motion {motion.motion_number}"
        if motion.outcome == "unknown":
            self.warnings.append(f"{where}: no outcome found")
        if len(motion.description) > 900:
            self.warnings.append(f"{where}: the wording looks too long")
        if motion.yes_count is not None:
            self.check_result(where, motion.outcome, motion.yes_count, motion.no_count)
        if not motion.votes:
            return
        names = [v.official_name for v in motion.votes]
        if len(names) != len(set(names)):
            self.warnings.append(f"{where}: a member is listed twice in the roll call")
        if members and set(names) != set(members):
            missing = sorted(set(members) ^ set(names))
            self.warnings.append(f"{where}: roll call doesn't match the board: {', '.join(missing)}")
        yes = sum(v.vote == "yes" for v in motion.votes)
        no = sum(v.vote == "no" for v in motion.votes)
        self.check_result(where, motion.outcome, yes, no)

    def check_result(self, where: str, outcome: str, yes: int, no: int):
        if outcome in ("passed", "failed") and (yes > no) != (outcome == "passed"):
            self.warnings.append(f"{where}: recorded as {outcome} but the vote was {yes}-{no}")

    def categorize_motion(self, description: str) -> str:
        """Categorize a motion based on its description."""
        description_lower = description.lower()

        if any(word in description_lower for word in ['budget', 'fiscal', 'appropriation', 'fund']):
            return "financial"
        elif any(word in description_lower for word in ['road', 'street', 'infrastructure']):
            return "infrastructure"
        elif any(word in description_lower for word in ['zone', 'zoning', 'planning', 'land use']):
            return "planning"
        elif any(word in description_lower for word in ['contract', 'agreement', 'attorney']):
            return "contract"
        elif any(word in description_lower for word in ['policy', 'resolution', 'ordinance']):
            return "administrative"
        elif any(word in description_lower for word in ['fire', 'police', 'safety', 'emergency']):
            return "public_safety"
        elif any(word in description_lower for word in ['agenda', 'minutes', 'adjourn']):
            return "procedural"
        elif any(word in description_lower for word in ['bill', 'payment', 'pay']):
            return "financial"
        else:
            return "other"

    def determine_motion_type(self, description: str) -> str:
        """Determine the type of motion."""
        description_lower = description.lower()

        if 'resolution' in description_lower:
            return "resolution"
        elif 'ordinance' in description_lower:
            return "ordinance"
        elif any(word in description_lower for word in ['agenda', 'minutes', 'adjourn']):
            return "consent"
        elif 'budget' in description_lower:
            return "budget"
        elif 'contract' in description_lower or 'agreement' in description_lower:
            return "contract"
        else:
            return "other"

    def extract_public_comments(self) -> list:
        """Extract public comment periods and timed public hearings."""
        marker = re.compile(
            rf"(?:(?P<open>open(?:ed)?)|(?P<close>closed?))\s+(?:(?:for|to)\s+)?(?:the\s+)?"
            rf"public\s+(?P<kind>comment|hearing)s?:?\s+(?:at\s+)?(?P<time>{TIME}|\d{{1,2}}:\d{{2}})"
            rf"|public\s+(?P<kind2>comment|hearing)s?\s+(?:(?P<open2>opened)|(?P<close2>closed))"
            rf"\s+(?:at\s+)?(?P<time2>{TIME})",
            re.IGNORECASE
        )
        comments = []
        current = None  # the open period, with the position where its text starts

        for match in marker.finditer(self.text):
            kind = (match["kind"] or match["kind2"]).lower()
            comment_type = "general" if kind == "comment" else "public_hearing"
            time = clean_time(match["time"] or match["time2"])

            if match["open"] or match["open2"]:
                if current:
                    self.warnings.append(f"Public {kind} period has no closing time")
                current = (PublicComment(comment_type=comment_type, start_time=time), match.end())
                comments.append(current[0])
            elif current and current[0].comment_type == comment_type:
                comment, start = current
                comment.end_time = time
                comment.summary = self.summarize_comments(self.text[start:match.start()])
                current = None

        if current:
            self.warnings.append("Last public comment period has no closing time")
        return comments

    def summarize_comments(self, section: str) -> str:
        """The first 500 characters of a comment period, or a note that there were none."""
        content = " ".join(section.split())
        if len(content) < 60 and re.match(r'(?:none\b|no (?:public )?comments?\b)', content, re.IGNORECASE):
            return "No public comments"
        return content if len(content) <= 500 else content[:499] + "\u2026"

    def extract_end_time(self) -> Optional[str]:
        """Extract meeting end time from adjournment."""
        match = re.search(
            rf'\badjourn\b[^.]{{0,60}}?at\s+({TIME})', self.text, re.IGNORECASE
        )
        return clean_time(match.group(1)) if match else None

    def extract(self) -> MeetingData:
        """Extract all meeting data from the PDF."""
        self.extract_text()
        self.check_is_minutes()

        header = self.extract_meeting_header()
        agenda_date = self.extract_agenda_posted_date()
        attendance, arrivals = self.extract_attendance()
        motions = self.extract_motions(members=attendance)
        comments = self.extract_public_comments()
        end_time = self.extract_end_time()

        return MeetingData(
            meeting_type=header["meeting_type"],
            meeting_date=header["meeting_date"],
            start_time=header["start_time"],
            end_time=end_time,
            agenda_posted_date=agenda_date,
            attendance=attendance,
            arrivals=arrivals,
            motions=motions,
            public_comments=comments,
            pdf_source=self.pdf_path.name,
            is_draft="draft" in self.pdf_path.name.lower(),
            warnings=self.warnings,
        )


def extract_meeting(pdf_path: str) -> MeetingData:
    """Convenience function to extract meeting data from a PDF."""
    extractor = MeetingMinutesExtractor(pdf_path)
    return extractor.extract()


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        data = extract_meeting(sys.argv[1])
        print(f"Meeting: {data.meeting_type} on {data.meeting_date}")
        print(f"Time: {data.start_time} - {data.end_time}")
        print(f"Agenda Posted: {data.agenda_posted_date}")
        print(f"Attendance: {len(data.attendance)} officials")
        for name, status in data.attendance.items():
            print(f"  - {name}: {status}")
        print(f"Motions: {len(data.motions)}")
        for m in data.motions:
            print(f"  {m.motion_number}. {m.description[:60]}...")
            print(f"     Mover: {m.mover}, Seconder: {m.seconder}")
            print(f"     Category: {m.category}, Outcome: {m.outcome}")
        print(f"Public Comments: {len(data.public_comments)}")
