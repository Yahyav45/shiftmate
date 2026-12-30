import unittest

from app.rotation import generate_rotation, parse_pattern
from app.validation import ValidationError


class ParsePatternTests(unittest.TestCase):
    def test_compact_pattern(self):
        self.assertEqual(
            parse_pattern("2M-2E-2N-2Off"),
            ["morning", "morning", "evening", "evening",
             "night", "night", "off", "off"],
        )

    def test_full_names_and_commas(self):
        self.assertEqual(
            parse_pattern("2-morning, 1-night, 3-off"),
            ["morning", "morning", "night", "off", "off", "off"],
        )

    def test_single_letters_default_to_one(self):
        self.assertEqual(parse_pattern("M-E-N-Off"),
                         ["morning", "evening", "night", "off"])

    def test_unknown_shift_rejected(self):
        with self.assertRaises(ValidationError):
            parse_pattern("2X-2Off")

    def test_empty_pattern_rejected(self):
        with self.assertRaises(ValidationError):
            parse_pattern("  ")


class GenerateRotationTests(unittest.TestCase):
    def test_generates_weeks_of_shifts(self):
        shifts = generate_rotation("2M-2E-2N-2Off", "2027-01-04", 2)
        self.assertEqual(len(shifts), 14)
        self.assertEqual(shifts[0]["date"], "2027-01-04")
        self.assertEqual(shifts[0]["shift_type"], "morning")
        self.assertEqual(shifts[-1]["date"], "2027-01-17")

    def test_pattern_repeats(self):
        shifts = generate_rotation("1N-1Off", "2027-01-04", 1)
        self.assertEqual(
            [s["shift_type"] for s in shifts],
            ["night", "off", "night", "off", "night", "off", "night"],
        )

    def test_default_times_applied(self):
        shifts = generate_rotation("1N-1Off", "2027-01-04", 1)
        self.assertEqual((shifts[0]["start_time"], shifts[0]["end_time"]),
                         ("22:00", "06:00"))
        self.assertIsNone(shifts[1]["start_time"])

    def test_invalid_weeks_rejected(self):
        for bad in (0, 53, "4", 1.5, True):
            with self.assertRaises(ValidationError):
                generate_rotation("2M-2Off", "2027-01-04", bad)

    def test_invalid_start_date_rejected(self):
        with self.assertRaises(ValidationError):
            generate_rotation("2M-2Off", "04-01-2027", 1)


if __name__ == "__main__":
    unittest.main()
