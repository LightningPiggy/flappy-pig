from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "assets"))
from orchard import Flight, FLYING, OVER, PAUSED, READY


class FlightTests(unittest.TestCase):
    def setUp(self):
        self.g = Flight(213, 6)

    def test_idle_to_flight_and_repeat_flap(self):
        g = self.g
        g.advance(90)
        self.assertEqual(g.state, READY)
        self.assertEqual(g.elapsed, 0)
        g.tap()
        self.assertEqual(g.state, FLYING)
        g.advance(90)
        self.assertLess(g.y, 76)
        g.tap()
        self.assertEqual(g.vy, -118)

    def test_pause_resume_does_not_add_momentum(self):
        g = self.g
        g.tap()
        g.advance(80)
        g.pause()
        self.assertEqual(g.state, PAUSED)
        before = (g.elapsed, g.y, g.vy, g.gates[0][0])
        g.advance(800)
        g.tap()
        self.assertEqual(g.state, FLYING)
        self.assertEqual(before, (g.elapsed, g.y, g.vy, g.gates[0][0]))

    def test_resume_grace_protects_a_falling_pig(self):
        g = self.g
        g.tap()
        g.vy = 160
        g.y = 103
        g.gates[0][0] = g.x
        g.pause()
        g.tap()
        for _ in range(6):
            g.advance(100)
        self.assertEqual((g.state, g.y, g.elapsed), (FLYING, 103, 0))
        g.tap()
        g.advance(25)
        self.assertEqual(g.state, FLYING)
        self.assertLess(g.y, 103)

    def test_even_scroll_per_display_frame(self):
        g = self.g
        g.tap()
        last = g.gates[0][0]
        for frame in range(1, 21):
            g.advance(25)
            self.assertEqual(g.elapsed, 25 * frame)
            self.assertAlmostEqual(last - g.gates[0][0], g.spacing * 25 / 1690)
            last = g.gates[0][0]

    def test_step_consistency(self):
        h = Flight(213, 6)
        g = self.g
        for model in (g, h):
            model.tap()
        for _ in range(10):
            g.advance(25)
        for _ in range(25):
            h.advance(10)
        self.assertEqual(g.__dict__, h.__dict__)
        h.advance(5000)
        self.assertEqual(h.elapsed, 350)

    def test_ceiling_and_floor(self):
        for y in (1, 152):
            g = self.g
            g.tap()
            g.y = y
            g.advance(10)
            self.assertEqual(g.state, OVER)

    def test_crash_and_retry(self):
        for y in (45, 108):
            g = self.g
            g.tap()
            g.gates[0][0] = g.x
            g.y = y
            g.advance(10)
            self.assertEqual(g.state, OVER)
            self.assertEqual(g.score, 0)
        g.tap()
        self.assertEqual(g.state, FLYING)
        self.assertGreater(g.gates[0][0], g.x)
        self.assertEqual(g.elapsed, 0)

    def test_bonus_once(self):
        g = self.g
        g.tap()
        g.gates[0][0] = g.x + 3
        g.advance(10)
        self.assertEqual(g.score, 1)
        self.assertEqual(g.bolts, 1)
        for i in range(5):
            g.advance(100)
        self.assertEqual((g.score, g.cleared, g.bolts), (2, 1, 1))

    def test_clear_without_bonus(self):
        g = self.g
        g.tap()
        g.gates[0][0] = g.x - 12
        g.advance(100)
        g.advance(100)
        self.assertEqual((g.score, g.cleared, g.bolts), (1, 1, 0))

    def test_spacing_leaves_manoeuvring_room_on_square_screens(self):
        for width in range(120, 302):
            g = Flight(width)
            self.assertGreaterEqual(g.spacing / g.scale, 89.99)

    def test_a_missed_gap_does_not_award_a_point(self):
        g = self.g
        g.tap()
        g.gates[0][0] = g.x + 22
        g.y = 48
        g.advance(100)
        self.assertEqual(g.state, OVER)
        self.assertEqual(g.score, 0)

    def test_long_runs_recycle_gates(self):
        for width in (120, 160, 213, 240, 266, 301):
            g = Flight(width, 6)
            g.tap()
            count = len(g.gates)
            for _ in range(4000):
                current = min((gate for gate in g.gates if not gate[4]), key=lambda gt: gt[0])
                if g.vy >= 0 and g.y >= current[1] + 6:
                    g.tap()
                g.advance(20)
                self.assertEqual(g.state, FLYING)
                self.assertEqual(len(g.gates), count)
                self.assertEqual(g.score, g.cleared + g.bolts)
                if g.cleared == 50:
                    break
            self.assertEqual(g.cleared, 50)
            self.assertGreater(g.bolts, 40)
            self.assertEqual(min(gt[2] for gt in g.gates), 26)
