import unittest
from datetime import datetime

from app.exports import shifts_to_csv, shifts_to_ics

SHIFTS = [
    {"id": 1, "date": "2027-01-04", "shift_type": "morning",
     "start_time": "06:00", "end_time": "14:00", "notes": ""},
    {"id": 2, "date": "2027-01-05", "shift_type": "night",
     "start_time": "22:00", "end_time": "06:00", "notes": "cover, please"},
    {"id": 3, "date": "2027-01-06", "shift_type": "off",
     "start_time": None, "end_time": None, "notes": ""},
]


class IcsTests(unittest.TestCase):
    def setUp(self):
        self.ics = shifts_to_ics(SHIFTS, now=datetime(2027, 1, 1, 0, 0, 0))

    def test_calendar_wrapper(self):
        self.assertTrue(self.ics.startswith("BEGIN:VCALENDAR"))
        self.assertTrue(self.ics.rstrip().endswith("END:VCALENDAR"))

    def test_one_event_per_working_shift(self):
        self.assertEqual(self.ics.count("BEGIN:VEVENT"), 2)  # off day skipped

    def test_night_shift_rolls_to_next_day(self):
        self.assertIn("DTSTART:20270105T220000", self.ics)
        self.assertIn("DTEND:20270106T060000", self.ics)

    def test_notes_are_escaped(self):
        self.assertIn(r"DESCRIPTION:cover\, please", self.ics)


class CsvTests(unittest.TestCase):
    def test_header_and_rows(self):
        lines = shifts_to_csv(SHIFTS).strip().splitlines()
        self.assertEqual(lines[0], "id,date,shift_type,start_time,end_time,notes")
        self.assertEqual(len(lines), 4)  # header + 3 shifts (off included)
        self.assertIn("off", lines[3])

    def test_comma_in_notes_is_quoted(self):
        self.assertIn('"cover, please"', shifts_to_csv(SHIFTS))


if __name__ == "__main__":
    unittest.main()
