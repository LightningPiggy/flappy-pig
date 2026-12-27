from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "assets"))
from orchard import HOVER_AT, LIFT, Flight, FLYING, OVER, PAUSED, READY


class FlightTests(unittest.TestCase):
    def setUp(self):
        self.g = Flight(213, 6)

    def test_sky_fades_through_dawn_and_resets_on_retry(self):
        for width in (120, 213, 267):
            g = Flight(width)
            g.tap()
            seen = [g.sky_step()]
            for _ in range(1700):
                for gate in g.gates:
                    gate[1] = 76
                g.y = 76
                g.advance(20, True)
                if g.sky_step() != seen[-1]:
                    seen.append(g.sky_step())
                if g.cleared == 18:
                    break
            self.assertEqual(seen, list(range(144)) + [0])
            g.cleared = 10
            g.pause()
            frozen = g.sky_step()
            g.advance(100)
            self.assertEqual(g.sky_step(), frozen)
            g.ready()
            self.assertEqual(g.sky_step(), 0)

    def test_first_tap_waits_for_a_second_flap_even_after_retry(self):
        g = self.g
        for _ in range(2):
            g.tap()
            for i in range(50):
                g.advance(100)
            self.assertTrue(g.takeoff)
            self.assertEqual((g.elapsed, g.vy, g.state), (HOVER_AT, 0, FLYING))
            g.tap()
            self.assertFalse(g.takeoff)
            before = g.y
            g.advance(25)
            self.assertLess(g.y, before)
            for i in range(35):
                g.advance(100)
            self.assertEqual(g.state, OVER)

    def test_hold_clears_first_gate_even_after_waiting(self):
        for width in (120, 160, 213, 800 / 3, 301):
            for wait in (False, True):
                for frame in (25, 33, 40, 50, 67, 75, 85, 100):
                    with self.subTest(width=width, wait=wait, frame=frame):
                        g = Flight(width)
                        g.tap()
                        if wait:
                            for _ in range(10):
                                g.advance(100)
                            g.tap()
                        for _ in range(2600 // frame):
                            g.advance(frame, held=True)
                        self.assertEqual((g.state, g.cleared), (FLYING, 1))
                        for _ in range(35):
                            g.advance(100)
                        self.assertEqual(g.state, OVER)

    def test_opening_three_gates_by_hold_or_regular_taps(self):
        for width in (120, 213, 800 / 3):
            for seed in range(10):
                for frame in (25, 50, 100):
                    for mode in ("hold", "tap"):
                        with self.subTest(width=width, seed=seed, frame=frame, mode=mode):
                            g = Flight(width, seed)
                            for ms in range(0, 6150, frame):
                                if ms == 0 or (mode == "tap" and ms % 1000 == 0):
                                    g.tap()
                                g.advance(frame, held=mode == "hold")
                            self.assertEqual((g.state, g.cleared), (FLYING, 3))

    def test_press_reverses_a_fall_in_one_frame(self):
        g = self.g
        g.tap()
        g.tap()
        for _ in range(12):
            g.advance(100)
        self.assertGreater(g.vy, 0)
        low = g.y
        g.tap()
        g.advance(50, held=True)
        self.assertLess(g.y, low)

    def test_rapid_retaps_do_not_launch_the_pig_above_the_opening(self):
        for interval in (200, 350, 500, 650, 800, 900, 1000):
            g = Flight(800 / 3)
            for ms in range(0, 6200, 25):
                if ms % interval == 0:
                    g.tap()
                before = g.y
                g.advance(25, held=(ms % interval < 75))
                self.assertLessEqual(abs(g.y - before), 1.0)
            self.assertEqual((g.state, g.cleared), (FLYING, 3))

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
        self.assertEqual(g.vy, -LIFT)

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

    def test_ceiling_is_recoverable_but_floor_still_ends_run(self):
        g = self.g
        g.tap()
        g.y = 8
        g.advance(100, held=True)
        self.assertEqual((g.y, g.state), (7, FLYING))
        g.advance(100)
        self.assertGreater(g.y, 7)
        g.y = 152
        g.advance(10)
        self.assertEqual(g.state, OVER)

    def test_hold_climbs_without_bobbing_then_release_glides(self):
        g = self.g
        g.tap()
        beats = 0
        for i in range(40):
            before = g.y
            beats += int(g.advance(25, held=True))
            self.assertLess(g.y, before)
        self.assertEqual(beats, 2)
        self.assertLess(g.y, 56)
        before = g.y
        for _ in range(4):
            g.advance(100)
        self.assertGreater(g.y, before)
        g.tap()
        g.advance(25)
        self.assertLess(g.vy, 0)

    def test_crash_and_retry(self):
        for y in (34, 118):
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
        g.y = 35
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
                if (g.takeoff and g.elapsed >= HOVER_AT) or (g.vy >= 0 and g.y >= current[1] + 6):
                    g.tap()
                g.advance(20)
                self.assertEqual(g.state, FLYING)
                self.assertEqual(len(g.gates), count)
                self.assertEqual(g.score, g.cleared + g.bolts)
                if g.cleared == 50:
                    break
            self.assertEqual(g.cleared, 50)
            self.assertGreater(g.bolts, 40)
            self.assertEqual(min(gt[2] for gt in g.gates), 30)
