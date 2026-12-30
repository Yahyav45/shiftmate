import unittest
from datetime import date

from app.sleep import sleep_duration_hours, summarise_sleep


def log(start, end):
    return {"start_datetime": start, "end_datetime": end}


class DurationTests(unittest.TestCase):
    def test_simple_duration(self):
        self.assertEqual(
            sleep_duration_hours("2027-01-04T23:00", "2027-01-05T07:00"), 8.0
        )

    def test_fractional_duration(self):
        self.assertEqual(
            sleep_duration_hours("2027-01-04T23:30", "2027-01-05T06:15"), 6.75
        )

    def test_daytime_sleep_after_night_shift(self):
        self.assertEqual(
            sleep_duration_hours("2027-01-05T08:00", "2027-01-05T14:00"), 6.0
        )


class SummaryTests(unittest.TestCase):
    def test_average_and_debt(self):
        logs = [
            log("2027-01-04T23:00", "2027-01-05T05:00"),  # 6h -> +2 debt
            log("2027-01-05T23:00", "2027-01-06T06:00"),  # 7h -> +1 debt
            log("2027-01-06T22:00", "2027-01-07T07:00"),  # 9h -> -1 debt
        ]
        summary = summarise_sleep(logs, reference_date=date(2027, 1, 7))
        self.assertEqual(summary["entries"], 3)
        self.assertEqual(summary["total_hours"], 22.0)
        self.assertEqual(summary["average_hours"], 7.33)
        self.assertEqual(summary["sleep_debt_hours"], 2.0)

    def test_debt_never_negative(self):
        logs = [log("2027-01-06T20:00", "2027-01-07T08:00")]  # 12h
        summary = summarise_sleep(logs, reference_date=date(2027, 1, 7))
        self.assertEqual(summary["sleep_debt_hours"], 0.0)

    def test_only_last_seven_days_counted(self):
        logs = [
            log("2026-12-20T23:00", "2026-12-21T03:00"),  # outside window
            log("2027-01-06T23:00", "2027-01-07T07:00"),  # inside
        ]
        summary = summarise_sleep(logs, reference_date=date(2027, 1, 7))
        self.assertEqual(summary["entries"], 1)
        self.assertEqual(summary["average_hours"], 8.0)

    def test_empty_logs(self):
        summary = summarise_sleep([], reference_date=date(2027, 1, 7))
        self.assertEqual(summary["entries"], 0)
        self.assertEqual(summary["average_hours"], 0.0)
        self.assertEqual(summary["sleep_debt_hours"], 0.0)


if __name__ == "__main__":
    unittest.main()
