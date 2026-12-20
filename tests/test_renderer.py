import unittest

from cub3d.renderer import minimap_cell_size, mouse_turn, texture_rows, wall_color, wall_span


class RendererMathTests(unittest.TestCase):
    def test_wall_height_is_inverse_to_distance(self) -> None:
        self.assertEqual(wall_span(600, 1.0), (0, 600))
        self.assertEqual(wall_span(600, 2.0), (150, 450))

    def test_close_wall_span_is_clipped_to_screen(self) -> None:
        self.assertEqual(wall_span(600, 0.5), (0, 600))

    def test_horizontal_side_is_darker(self) -> None:
        self.assertEqual(wall_color(0), (190, 190, 190))
        self.assertEqual(wall_color(1), (140, 140, 140))

    def test_texture_rows_are_cropped_for_a_close_wall(self) -> None:
        self.assertEqual(texture_rows(600, 1200, 0, 600), (16, 48))
        self.assertEqual(texture_rows(600, 600, 0, 600), (0, 64))

    def test_minimap_scale_fits_map_in_corner(self) -> None:
        self.assertEqual(minimap_cell_size(15, 15), 12)
        self.assertEqual(minimap_cell_size(100, 10), 2)

    def test_mouse_delta_rotates_both_directions(self) -> None:
        self.assertAlmostEqual(mouse_turn(10), 0.03)
        self.assertAlmostEqual(mouse_turn(-10), -0.03)


if __name__ == "__main__":
    unittest.main()
