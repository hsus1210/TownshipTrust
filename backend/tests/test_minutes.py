"""Check the minutes parser and loader against hand-transcribed votes.

Run from the backend folder:  python3 -m unittest discover tests
"""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BACKEND = Path(__file__).parent.parent
sys.path.insert(0, str(BACKEND))

import database
from extraction import data_loader
from extraction.pdf_extractor import MeetingMinutesExtractor, NotMinutesError, extract_meeting

PDFS = BACKEND.parent / "data" / "pdfs"
EXPECTED = json.loads((Path(__file__).parent / "fixtures" / "board_minutes_votes.json").read_text())["minutes"]


def surname(name):
    return name.split()[-1]


class ParserTest(unittest.TestCase):
    maxDiff = None

    def test_minutes_match_the_transcription(self):
        for meeting in EXPECTED:
            path = PDFS / meeting["pdf"]
            with self.subTest(pdf=meeting["pdf"]):
                if not path.exists():
                    self.skipTest(f"{path.name} is not in data/pdfs")
                data = extract_meeting(str(path))
                self.assertEqual(str(data.meeting_date), meeting["meeting_date"])
                self.assertEqual(data.meeting_type, "regular")
                self.assertEqual(len(data.attendance), 7)
                self.assertEqual(
                    sorted(surname(n) for n, status in data.attendance.items() if status == "absent"),
                    meeting["absent_at_roll_call"])
                self.assertEqual(data.warnings, [])
                self.assertEqual(
                    [{"number": m.motion_number, "mover": surname(m.mover), "seconder": surname(m.seconder),
                      "outcome": m.outcome, "amount": m.financial_amount,
                      "votes": {surname(v.official_name): v.vote for v in m.votes}} for m in data.motions],
                    [{k: m[k] for k in ("number", "mover", "seconder", "outcome", "amount", "votes")}
                     for m in meeting["motions"]])

    def test_agenda_packet_is_refused(self):
        # This packet contains the previous month's minutes
        with self.assertRaises(NotMinutesError):
            extract_meeting(str(PDFS / "250909p.pdf"))

    def parse(self, text):
        extractor = MeetingMinutesExtractor("test.pdf")
        extractor.text = text
        return extractor.extract_motions(), extractor.warnings

    def test_voice_vote_does_not_take_the_next_roll_call(self):
        motions, _ = self.parse(
            "CLERK MEINBURG MOVED, supported by Treasurer Peck to approve minutes.\nTHE MOTION CARRIED.\n"
            "TREASURER PECK MOVED, supported by Clerk Meinburg to pay the bills.\nROLL CALL VOTE\n"
            "AYES: Peck, Meinburg,\nNAYS: Bain, Minarik and Upleger.\nTHE MOTION FAILED.\n")
        self.assertEqual([(m.outcome, len(m.votes)) for m in motions], [("passed", 0), ("failed", 5)])

    def test_motion_to_table_written_in_the_other_order(self):
        motions, _ = self.parse(
            "TREASURER PECK MOTIONED, supported by Clerk Meinburg to approve\nRESOLUTION 24-08.\n"
            "TREASURER PECK MOTIONED to amend previous to table, RESOLUTION 24-08,\n"
            "supported by Clerk Meinburg.\nAYES: Thorsby\nNAYS: None\nTHE MOTION CARRIED\n")
        self.assertEqual([m.outcome for m in motions], ["superseded", "passed"])

    def test_contradictions_are_flagged(self):
        _, warnings = self.parse(
            "TRUSTEE BAIN MOVED, supported by Trustee Nobody to repave the lot.\n"
            "AYES: Bain\nNAYS: Peck, Minarik\nTHE MOTION CARRIED.\n")
        self.assertEqual(warnings, ["Unknown name: 'Nobody'", "Motion 1: recorded as passed but the vote was 1-2"])


class LoaderTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        patch = mock.patch.object(database, "DB_PATH", self.folder / "test.db")
        patch.start()
        self.addCleanup(patch.stop)
        self.quietly(database.init_db)

    def quietly(self, function, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return function(*args)

    def load(self, name, saved_as=None):
        target = self.folder / (saved_as or name)
        shutil.copy(PDFS / name, target)
        return self.quietly(data_loader.process_pdf, target)["status"]

    def rows(self, query):
        conn = database.get_connection()
        result = [tuple(r) for r in conn.execute(query)]
        conn.close()
        return result

    COUNTS = """SELECT (SELECT COUNT(*) FROM meetings), (SELECT COUNT(*) FROM motions),
                       (SELECT COUNT(*) FROM votes), (SELECT COUNT(*) FROM officials),
                       (SELECT COUNT(*) FROM public_comments), (SELECT COUNT(*) FROM processed_files)"""

    def test_loading_twice_changes_nothing(self):
        self.assertEqual(self.load("250812m.pdf"), "success")
        first = self.rows(self.COUNTS)
        self.assertEqual(first, [(1, 7, 28, 7, 2, 1)])
        self.assertEqual(self.load("250812m.pdf"), "success")
        self.assertEqual(self.rows(self.COUNTS), first)

    def test_draft_does_not_replace_approved_minutes(self):
        self.assertEqual(self.load("251014draft-minutes.pdf"), "success")
        self.assertEqual(self.load("251014draft-minutes.pdf", "251014m.pdf"), "success")
        self.assertEqual(self.load("251014draft-minutes.pdf"), "skipped")
        self.assertEqual(self.rows("SELECT pdf_source FROM meetings"), [("251014m.pdf",)])

    def test_late_arrival_and_quorum(self):
        self.load("250610m.pdf")
        self.assertEqual(self.rows("SELECT quorum_present FROM meetings"), [(1,)])
        self.assertEqual(
            self.rows("SELECT o.name, a.status FROM attendance a JOIN officials o ON o.id = a.official_id "
                      "WHERE a.arrival_time = '6:07 PM'"),
            [("Andrew Eichorn", "present")])

    def test_packet_and_junk_load_nothing(self):
        self.assertEqual(self.load("250909p.pdf"), "skipped")
        (self.folder / "junk.pdf").write_text("not a pdf")
        self.assertEqual(self.quietly(data_loader.process_pdf, self.folder / "junk.pdf")["status"], "failed")
        self.assertEqual(self.rows(self.COUNTS), [(0, 0, 0, 0, 0, 0)])


if __name__ == "__main__":
    unittest.main()
