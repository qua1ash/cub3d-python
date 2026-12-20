import unittest

from cub3d.renderer import wall_color, wall_span


class RendererMathTests(unittest.TestCase):
    def test_wall_height_is_inverse_to_distance(self) -> None:
        self.assertEqual(wall_span(600, 1.0), (0, 600))
        self.assertEqual(wall_span(600, 2.0), (150, 450))

    def test_close_wall_span_is_clipped_to_screen(self) -> None:
        self.assertEqual(wall_span(600, 0.5), (0, 600))

    def test_horizontal_side_is_darker(self) -> None:
        self.assertEqual(wall_color(0), (190, 190, 190))
        self.assertEqual(wall_color(1), (140, 140, 140))


if __name__ == "__main__":
    unittest.main()
