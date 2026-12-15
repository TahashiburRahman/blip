"""Deterministic motion checks without Tk or a display."""

import unittest

from blip_next.motion import Motion


class MotionTests(unittest.TestCase):
    def test_cadence_and_secondary_motion(self):
        def run(hz):
            motion = Motion()
            x = 0
            for i in range(2 * hz + 1):
                frame = motion.step(i / hz, x, 900, "Roam")
                x = frame.x
            return frame

        slow, fast = run(10), run(60)
        self.assertLessEqual(abs(slow.x - fast.x), 1)
        self.assertTrue(74 <= fast.x <= 77)
        self.assertGreater(fast.lean, 0.95)
        self.assertLess(fast.scarf, -0.4)
        self.assertAlmostEqual(slow.bob, fast.bob, delta=0.02)

    def test_both_edges_and_trailing_cloth(self):
        motion = Motion()
        x = 0
        turns = []
        previous = None
        for i in range(400):
            frame = motion.step(i / 60, x, 80, "Roam")
            self.assertLessEqual(abs(frame.x - x), 1)
            self.assertTrue(0 <= frame.x <= 80)
            self.assertTrue(0 <= frame.speed <= 1)
            for channel in (frame.bob, frame.lean, frame.scarf):
                self.assertLessEqual(abs(channel), 1)
            if previous is not None and previous.direction != frame.direction:
                turns.append(frame.x)
                self.assertLess(frame.speed, 0.06)
                self.assertGreater(frame.scarf * frame.direction, 0)
            previous = frame
            x = frame.x
        self.assertEqual(turns, [80, 0])

    def test_focus_drag_suspend_and_tiny_screen(self):
        motion = Motion()
        motion.step(0, 10, 500, "Roam")
        frame = motion.step(1000, 10, 500, "Roam")
        self.assertLessEqual(frame.x, 17)
        frame = motion.step(1001, 350, 500, "Perch")
        self.assertEqual(
            (frame.x, frame.speed, frame.bob, frame.lean, frame.scarf),
            (350, 0, 0, 0, 0),
        )
        self.assertEqual(motion.step(3000, 350, 500, "Roam").x, 350)
        self.assertEqual(motion.step(3001, 350, -10, "Roam").x, 0)

    def test_follow_stops_inside_comfort_radius(self):
        motion = Motion()
        x = 0
        for i in range(101):
            frame = motion.step(i / 20, x, 400, "Follow cursor", 200)
            self.assertTrue(x <= frame.x <= 170)
            x = frame.x
        self.assertEqual((x, frame.speed), (170, 0))
        self.assertEqual(motion.step(5.1, x, 400, "Follow cursor", 175).x, x)
        moving = motion.step(5.2, x, 400, "Follow cursor", 5)
        self.assertLess(moving.x, x)
        frame = motion.step(5.3, moving.x, 400, "Follow cursor")
        self.assertEqual(frame.x, moving.x)
        self.assertEqual(frame.speed, 0)
