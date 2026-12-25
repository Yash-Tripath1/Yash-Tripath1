import datetime
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from scripts.pollinator import route, save


class CalendarTests(unittest.TestCase):
    def test_serpentine_path_covers_active_days_once(self):
        days = {0: 2, 6: 1, 7: 1, 13: 4, 15: 0, 258: 6}
        self.assertEqual(list(route(days)), [0, 6, 13, 7, 258])

    def test_animation_loops_and_changes_cells(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.gif"
            save({0: 1, 1: 3}, datetime.date(2026, 4, 11), path)
            with Image.open(path) as image:
                self.assertEqual(image.info["loop"], 0)
                self.assertGreater(image.n_frames, 4)
                initial = image.convert("RGB").getpixel((54, 108))
                image.seek(image.n_frames - 1)
                self.assertNotEqual(image.convert("RGB").getpixel((54, 108)), initial)
