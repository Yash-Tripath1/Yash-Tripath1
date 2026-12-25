import datetime
import unittest
import xml.etree.ElementTree as ET

from scripts.pollinator import render


class CalendarTests(unittest.TestCase):
    def test_active_days(self):
        svg = render({0: 1, 35: 5, 258: 3}, datetime.date(2026, 4, 11))
        ET.fromstring(svg)
        self.assertEqual(svg.count('class="nectar"'), 3)
        self.assertIn("25 Dec 2026", svg)
        self.assertIn("prefers-reduced-motion", svg)
        self.assertNotIn("COMMITS", svg)

    def test_no_activity(self):
        svg = render({}, datetime.date(2026, 1, 1))
        ET.fromstring(svg)
        self.assertNotIn('class="bee"', svg)
