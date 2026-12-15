from unittest import TestCase

from blip_next.sketch import embellish


class SketchRemasterTests(TestCase):
    def test_manual_shape_changes_the_remix_but_input_stays_unchanged(self):
        horizontal = [[(x, 35) for x in range(25, 150, 10)]]
        vertical = [[(35, y) for y in range(25, 150, 10)]]
        self.assertEqual(embellish(horizontal, 330, 190)[0], "Wind trail")
        self.assertEqual(embellish(vertical, 330, 190)[0], "Leaf flourish")
        self.assertEqual(horizontal[0][0], (25, 35))
        self.assertEqual(vertical[0][-1], (35, 145))

    def test_inspiration_varies_without_a_sketch(self):
        self.assertNotEqual(embellish([], 300, 170, 0), embellish([], 300, 170, 1))
