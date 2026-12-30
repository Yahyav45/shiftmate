import unittest
from datetime import date

from app import services
from app.db import connect
from app.validation import ValidationError


class ShiftCrudTests(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_create_with_default_times(self):
        shift = services.create_shift(
            self.conn, {"date": "2027-01-04", "shift_type": "night"}
        )
        self.assertEqual(shift["start_time"], "22:00")
        self.assertEqual(shift["end_time"], "06:00")
        self.assertIsNotNone(shift["id"])

    def test_create_off_shift_has_no_times(self):
        shift = services.create_shift(
            self.conn,
            {"date": "2027-01-04", "shift_type": "off",
             "start_time": "09:00", "end_time": "17:00"},
        )
        self.assertIsNone(shift["start_time"])
        self.assertIsNone(shift["end_time"])

    def test_create_invalid_type_rejected(self):
        with self.assertRaises(ValidationError):
            services.create_shift(
                self.conn, {"date": "2027-01-04", "shift_type": "graveyard"}
            )

    def test_create_invalid_date_rejected(self):
        with self.assertRaises(ValidationError):
            services.create_shift(
                self.conn, {"date": "2027-02-30", "shift_type": "morning"}
            )

    def test_update_and_delete(self):
        shift = services.create_shift(
            self.conn, {"date": "2027-01-04", "shift_type": "morning"}
        )
        updated = services.update_shift(
            self.conn, shift["id"],
            {"date": "2027-01-05", "shift_type": "evening", "notes": "swap"},
        )
        self.assertEqual(updated["shift_type"], "evening")
        self.assertEqual(updated["notes"], "swap")

        self.assertTrue(services.delete_shift(self.conn, shift["id"]))
        self.assertIsNone(services.get_shift(self.conn, shift["id"]))
        self.assertFalse(services.delete_shift(self.conn, shift["id"]))

    def test_update_missing_shift_returns_none(self):
        self.assertIsNone(
            services.update_shift(
                self.conn, 999, {"date": "2027-01-04", "shift_type": "morning"}
            )
        )

    def test_list_filter_by_month(self):
        services.create_shift(self.conn, {"date": "2027-01-04", "shift_type": "morning"})
        services.create_shift(self.conn, {"date": "2027-02-04", "shift_type": "morning"})
        self.assertEqual(len(services.list_shifts(self.conn, month="2027-01")), 1)
        with self.assertRaises(ValidationError):
            services.list_shifts(self.conn, month="2027-13")

    def test_rotation_generate_and_replace(self):
        created = services.generate_and_store_rotation(
            self.conn,
            {"pattern": "2M-2N-2Off", "start_date": "2027-01-04", "weeks": 2},
        )
        self.assertEqual(len(created), 14)
        # Regenerating with replace_existing must not duplicate rows.
        services.generate_and_store_rotation(
            self.conn,
            {"pattern": "2M-2N-2Off", "start_date": "2027-01-04",
             "weeks": 2, "replace_existing": True},
        )
        self.assertEqual(len(services.list_shifts(self.conn)), 14)


class SleepCrudTests(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_create_computes_duration(self):
        log = services.create_sleep_log(
            self.conn,
            {"start_datetime": "2027-01-04T23:30",
             "end_datetime": "2027-01-05T06:30"},
        )
        self.assertEqual(log["duration_hours"], 7.0)

    def test_end_before_start_rejected(self):
        with self.assertRaises(ValidationError):
            services.create_sleep_log(
                self.conn,
                {"start_datetime": "2027-01-05T07:00",
                 "end_datetime": "2027-01-05T06:00"},
            )

    def test_over_24_hours_rejected(self):
        with self.assertRaises(ValidationError):
            services.create_sleep_log(
                self.conn,
                {"start_datetime": "2027-01-04T07:00",
                 "end_datetime": "2027-01-05T08:00"},
            )


class StatsTests(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        services.generate_and_store_rotation(
            self.conn,
            {"pattern": "2M-2E-2N-2Off", "start_date": "2027-01-01", "weeks": 2},
        )
        services.create_sleep_log(
            self.conn,
            {"start_datetime": "2027-01-09T23:00",
             "end_datetime": "2027-01-10T05:00"},
        )

    def tearDown(self):
        self.conn.close()

    def test_dashboard_stats(self):
        stats = services.dashboard_stats(self.conn, today=date(2027, 1, 10))
        self.assertEqual(stats["month"], "2027-01")
        self.assertEqual(stats["total_shifts_this_month"], 14)
        self.assertEqual(
            sum(stats["counts_by_type"].values()), 14
        )
        self.assertEqual(
            stats["night_shifts_this_month"], stats["counts_by_type"]["night"]
        )
        self.assertIsNotNone(stats["next_shift"])
        self.assertGreaterEqual(stats["next_shift"]["date"], "2027-01-10")
        self.assertEqual(stats["sleep_last_7_days"]["average_hours"], 6.0)
        self.assertEqual(stats["sleep_last_7_days"]["sleep_debt_hours"], 2.0)


if __name__ == "__main__":
    unittest.main()
