"""Paving of the famous squares (pipeline/squares.py): python tests/squares_test.py"""
import re
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import ground_look  # noqa: E402
import squares  # noqa: E402


class Squares(unittest.TestCase):
    def test_table(self):
        for s in squares.SQUARES:
            self.assertTrue(s.outline.is_valid, s.look)
            self.assertIn(s.look, ground_look.NUMBER)

    def test_every_framed_look_has_a_pattern(self):
        table = re.search(r"^const PATTERN = \{\n(.*?)^\};", (ROOT / "web/src/world/paving.js").read_text(), re.S | re.M).group(1)
        names = re.findall(r"(\w+):", re.sub(r"\{.*?\}", "0", table))               # without the sizes and colours of the squares of plain slabs
        self.assertEqual(set(names), {s.look for s in squares.SQUARES if s.at})

    def test_frame(self):
        """x to the right of somebody who looks at the building, y towards him"""
        (e, n), = squares.turned((100.0, 200.0), 180.0, [(3.0, 7.0)])       # the building looks south: right is east
        self.assertAlmostEqual(e, 103.0)
        self.assertAlmostEqual(n, 193.0)

    def test_only_paved_ground_changes(self):
        at = squares.SQUARES[2].outline.representative_point()
        points, classes = np.array([[at.x, at.y]] * 3 + [[0.0, 5000.0]]), np.array(["plaza", "road", None, "plaza"], object)
        looks = np.zeros(4, int)
        framed = squares.lay([squares.SQUARES[2]], points, classes, np.array(["sett", "asphalt", None, "sett"], object), looks, ground_look.NUMBER)
        self.assertEqual(looks.tolist(), [ground_look.NUMBER["basilica"], 0, 0, 0])
        self.assertEqual(framed.tolist(), [True, False, False, False])


if __name__ == "__main__":
    unittest.main()
