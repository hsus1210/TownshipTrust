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


@dataclass
class Motion:
    """A motion/resolution from a meeting."""
    motion_number: int
    description: str
    mover: Optional[str] = None
    seconder: Optional[str] = None
    outcome: str = "passed"  # 'passed', 'failed', 'tabled', 'withdrawn'
    vote_type: str = "voice"  # 'roll_call', 'voice', 'unanimous', 'consent'
    votes: list = field(default_factory=list)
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
    attendance: dict = field(default_factory=dict)  # name -> 'present'/'absent'/'excused'
    motions: list = field(default_factory=list)
    public_comments: list = field(default_factory=list)
    pdf_source: Optional[str] = None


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
    }

    # Short name to full name mapping
    SHORT_NAMES = {
        "Thorsby": "Frederick R. Thorsby",
        "Meinburg": "Wendy D. Meinburg",
        "Peck": "Terry A. Peck",
        "Bain": "William Bain",
        "Minarik": "Linda Minarik",
        "Minark": "Linda Minarik",  # Common typo in minutes
        "Upleger": "Joshua Upleger",
        "Eichorn": "Andrew Eichorn",
    }

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.text = ""
        self.pages = []

    def extract_text(self) -> str:
        """Extract all text from the PDF."""
        with pdfplumber.open(self.pdf_path) as pdf:
            self.pages = [page.extract_text() or "" for page in pdf.pages]
            self.text = "\n".join(self.pages)
        return self.text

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

        # Match meeting type
        if re.search(r'SPECIAL.*MEETING', self.text, re.IGNORECASE):
            result["meeting_type"] = "special"
        elif re.search(r'BUDGET.*MEETING', self.text, re.IGNORECASE):
            result["meeting_type"] = "budget"
        elif re.search(r'PLANNING', self.text, re.IGNORECASE):
            result["meeting_type"] = "planning"

        # Extract date - pattern: "DATE JANUARY 14TH, 2025"
        date_match = re.search(
            r'DATE\s+([A-Z]+\s+\d+(?:ST|ND|RD|TH)?,?\s+\d{4})',
            self.text,
            re.IGNORECASE
        )
        if date_match:
            result["meeting_date"] = self.parse_date(date_match.group(1))

        # Extract time - pattern: "TIME: 6:00 P.M."
        time_match = re.search(r'TIME:?\s*(\d{1,2}:\d{2}\s*[AP]\.?M\.?)', self.text, re.IGNORECASE)
        if time_match:
            result["start_time"] = time_match.group(1).replace(".", "").upper()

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

    def extract_attendance(self) -> dict:
        """Extract roll call attendance."""
        attendance = {}

        # Find ROLL CALL section
        roll_match = re.search(
            r'ROLL\s+CALL:?\s*([^\n]+)',
            self.text,
            re.IGNORECASE
        )
        if roll_match:
            present_names = roll_match.group(1)
            # Split by comma and "and"
            names = re.split(r',\s*|\s+and\s+', present_names)
            for name in names:
                name = name.strip()
                if name in self.SHORT_NAMES:
                    attendance[self.SHORT_NAMES[name]] = "present"

        # Find MEMBERS ABSENT section
        absent_match = re.search(
            r'MEMBERS\s+ABSENT:?\s*([^\n]+)',
            self.text,
            re.IGNORECASE
        )
        if absent_match:
            absent_text = absent_match.group(1).strip()
            if absent_text.lower() != "none":
                names = re.split(r',\s*|\s+and\s+', absent_text)
                for name in names:
                    name = name.strip()
                    if name in self.SHORT_NAMES:
                        attendance[self.SHORT_NAMES[name]] = "absent"

        return attendance

    def extract_motions(self) -> list:
        """Extract all motions from the meeting."""
        motions = []
        motion_number = 0

        # Pattern for motions: "NAME MOVED/MOTIONED, supported by NAME"
        motion_pattern = re.compile(
            r'(?:TRUSTEE\s+|CLERK\s+|TREASURER\s+|SUPERVISOR\s+)?'
            r'(\w+)\s+(?:MOVED|MOTIONED),?\s+supported\s+by\s+'
            r'(?:Trustee\s+|Clerk\s+|Treasurer\s+|Supervisor\s+)?(\w+)\s+to\s+(.+?)(?=\n\n|\nAfter|\nACTION|\nTHE MOTION|\nROLL CALL)',
            re.IGNORECASE | re.DOTALL
        )

        for match in motion_pattern.finditer(self.text):
            motion_number += 1
            mover = match.group(1).strip()
            seconder = match.group(2).strip()
            description = match.group(3).strip()

            # Clean up description
            description = re.sub(r'\s+', ' ', description)
            description = description.rstrip('.')

            motion = Motion(
                motion_number=motion_number,
                description=description,
                mover=self.SHORT_NAMES.get(mover, mover),
                seconder=self.SHORT_NAMES.get(seconder, seconder),
            )

            # Categorize the motion
            motion.category = self.categorize_motion(description)
            motion.motion_type = self.determine_motion_type(description)

            # Extract financial amount if present
            amount_match = re.search(r'\$([0-9,]+(?:\.\d{2})?)', description)
            if amount_match:
                motion.financial_amount = float(amount_match.group(1).replace(',', ''))

            # Look for vote information after this motion
            motion_end = match.end()
            vote_section = self.text[motion_end:motion_end + 500]

            # Check for roll call vote
            if "ROLL CALL VOTE" in vote_section:
                motion.vote_type = "roll_call"
                motion.votes = self.extract_roll_call_votes(vote_section)
            elif "THE MOTION CARRIED" in vote_section:
                motion.vote_type = "voice"
                motion.outcome = "passed"
            elif "THE MOTION FAILED" in vote_section:
                motion.vote_type = "voice"
                motion.outcome = "failed"

            motions.append(motion)

        return motions

    def extract_roll_call_votes(self, text: str) -> list:
        """Extract individual votes from a roll call vote section."""
        votes = []

        # Pattern: AYES: Name1, Name2, Name3 and Name4
        ayes_match = re.search(r'AYES?:?\s*([^\n]+)', text, re.IGNORECASE)
        if ayes_match:
            ayes_text = ayes_match.group(1).strip()
            if ayes_text.lower() != "none":
                names = re.split(r',\s*|\s+and\s+', ayes_text)
                for name in names:
                    name = name.strip()
                    if name and name in self.SHORT_NAMES:
                        votes.append(Vote(self.SHORT_NAMES[name], "yes"))

        # Pattern: NAYS: Name1, Name2
        nays_match = re.search(r'NAYS?:?\s*([^\n]+)', text, re.IGNORECASE)
        if nays_match:
            nays_text = nays_match.group(1).strip()
            if nays_text.lower() != "none":
                names = re.split(r',\s*|\s+and\s+', nays_text)
                for name in names:
                    name = name.strip()
                    if name and name in self.SHORT_NAMES:
                        votes.append(Vote(self.SHORT_NAMES[name], "no"))

        # Pattern: ABSENT: Name1
        absent_match = re.search(r'ABSENT:?\s*([^\n]+)', text, re.IGNORECASE)
        if absent_match:
            absent_text = absent_match.group(1).strip()
            if absent_text.lower() != "none":
                names = re.split(r',\s*|\s+and\s+', absent_text)
                for name in names:
                    name = name.strip()
                    if name and name in self.SHORT_NAMES:
                        votes.append(Vote(self.SHORT_NAMES[name], "absent"))

        return votes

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
        """Extract public comment periods."""
        comments = []

        # Pattern for general public comments
        general_pattern = re.compile(
            r'(?:OPEN(?:ED)?(?:\s+FOR|\s+TO)?\s+PUBLIC\s+COMMENT)\s+at\s+(\d{1,2}:\d{2}\s*[AP]\.?M\.?).*?'
            r'(?:CLOSE[D]?(?:\s+FOR|\s+TO)?\s+PUBLIC\s+COMMENT)\s+at\s+(\d{1,2}:\d{2}\s*[AP]\.?M\.?)',
            re.IGNORECASE | re.DOTALL
        )

        for match in general_pattern.finditer(self.text):
            start_time = match.group(1).replace(".", "").upper()
            end_time = match.group(2).replace(".", "").upper()
            section_text = match.group(0)

            comment = PublicComment(
                comment_type="general",
                start_time=start_time,
                end_time=end_time,
            )

            # Check if any comments were made
            if "no comment" in section_text.lower():
                comment.summary = "No public comments"
            else:
                # Try to extract comment content
                comment.summary = self.extract_comment_content(section_text)

            comments.append(comment)

        # Pattern for public hearings
        hearing_pattern = re.compile(
            r'OPEN(?:ED)?(?:\s+FOR)?\s+PUBLIC\s+HEARING\s+at\s+(\d{1,2}:\d{2}\s*[AP]\.?M\.?).*?'
            r'CLOSE[D]?(?:\s+FOR)?\s+PUBLIC\s+HEARING\s+at\s+(\d{1,2}:\d{2}\s*[AP]\.?M\.?)',
            re.IGNORECASE | re.DOTALL
        )

        for match in hearing_pattern.finditer(self.text):
            start_time = match.group(1).replace(".", "").upper()
            end_time = match.group(2).replace(".", "").upper()

            comment = PublicComment(
                comment_type="public_hearing",
                start_time=start_time,
                end_time=end_time,
            )
            comments.append(comment)

        return comments

    def extract_comment_content(self, section_text: str) -> str:
        """Extract actual comment content from a public comment section."""
        # Remove the open/close markers
        content = re.sub(
            r'(?:OPEN(?:ED)?|CLOSE[D]?).*?(?:COMMENT|HEARING).*?(?:at\s+\d{1,2}:\d{2}\s*[AP]\.?M\.?)',
            '',
            section_text,
            flags=re.IGNORECASE
        )
        content = content.strip()

        if content and len(content) > 10:
            return content[:500]  # Limit length
        return "Comments recorded"

    def extract_end_time(self) -> Optional[str]:
        """Extract meeting end time from adjournment."""
        match = re.search(
            r'adjourn.*?at\s+(\d{1,2}:\d{2}\s*[AP]\.?M\.?)',
            self.text,
            re.IGNORECASE
        )
        if match:
            return match.group(1).replace(".", "").upper()
        return None

    def extract(self) -> MeetingData:
        """Extract all meeting data from the PDF."""
        self.extract_text()

        header = self.extract_meeting_header()
        agenda_date = self.extract_agenda_posted_date()
        attendance = self.extract_attendance()
        motions = self.extract_motions()
        comments = self.extract_public_comments()
        end_time = self.extract_end_time()

        return MeetingData(
            meeting_type=header["meeting_type"],
            meeting_date=header["meeting_date"],
            start_time=header["start_time"],
            end_time=end_time,
            agenda_posted_date=agenda_date,
            attendance=attendance,
            motions=motions,
            public_comments=comments,
            pdf_source=self.pdf_path.name,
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
