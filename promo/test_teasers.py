import unittest
from make_teasers import CANVASES, layout


class LayoutTests(unittest.TestCase):
    def test_gameplay_and_proof_have_disjoint_rectangles(self):
        for w, h in CANVASES.values():
            game, proof = layout(w, h)
            for x, y, width, height in (game, proof):
                self.assertGreaterEqual(min(x, y), 0)
                self.assertLessEqual(x + width, w)
                self.assertLessEqual(y + height, h)
            ax, ay, aw, ah = game
            bx, by, bw, bh = proof
            self.assertTrue(ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)

    def test_social_safe_area_keeps_proof_outside_app_chrome(self):
        _, (x, y, w, h) = layout(1080, 1920)
        self.assertLessEqual(x + w, 930)
        self.assertLessEqual(y + h, 1560)
