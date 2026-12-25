import datetime
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from scripts.pollinator import parse, route, save


class CalendarTests(unittest.TestCase):
    def test_weekday_rows_and_partial_week(self):
        levels = [1, 0, 0, 0, 0, 0, 3, 4, 0, 0, 0, 0, 0, 2, 0, 1]
        self.assertEqual(list(route(levels)), [0, 6, 13, 7, 15])

    def test_public_grid_is_reordered_by_date(self):
        start = datetime.date(2025, 12, 21)
        rows = [f'<td data-level="{i % 5}" data-date="{start + datetime.timedelta(days=i)}"></td>'
                for i in range(370)]
        html = "".join("".join(rows[i::7]) for i in range(7))
        levels, first = parse(html)
        self.assertEqual(first, start)
        self.assertEqual(levels, [i % 5 for i in range(370)])
        with self.assertRaises(ValueError):
            parse(html.replace(rows[100], ""))

    def test_animation_loops_in_both_themes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.gif"
            for theme in ("light", "dark"):
                save([1, 3], datetime.date(2025, 12, 21), theme, path)
                with Image.open(path) as image:
                    self.assertEqual(image.info["loop"], 0)
                    self.assertGreater(image.n_frames, 4)
                    initial = image.convert("RGB").tobytes()
                    image.seek(3)
                    self.assertNotEqual(image.convert("RGB").tobytes(), initial)
