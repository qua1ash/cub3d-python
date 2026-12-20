import math
from pathlib import Path
import tempfile
import unittest

from cub3d.player import Player
from cub3d.raycast import camera_x, cast_ray, ray_direction, texture_x, wall_facing
from cub3d.scene import parse_scene


HEADER = """NO north.png
SO south.png
WE west.png
EA east.png
F 60,70,80
C 150,190,230
"""
MAP = """11111
10001
10N01
10001
11111
"""


class RaycastTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp_dir.name)
        for side in ("north", "south", "west", "east"):
            (self.folder / f"{side}.png").write_bytes(b"test texture")
        scene_path = self.folder / "scene.cub"
        scene_path.write_text(HEADER + "\n" + MAP, encoding="utf-8")
        self.scene = parse_scene(scene_path)
        self.player = Player.from_scene(self.scene)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_camera_x_spans_screen(self) -> None:
        self.assertEqual(camera_x(0, 100), -1.0)
        self.assertEqual(camera_x(50, 100), 0.0)
        self.assertAlmostEqual(camera_x(99, 100), 0.98)

    def test_center_ray_matches_player_direction(self) -> None:
        self.assertEqual(ray_direction(self.player, 0.0), (0.0, -1.0))

    def test_player_rotation_preserves_camera_vectors(self) -> None:
        plane_length = math.hypot(self.player.plane_x, self.player.plane_y)
        self.player.rotate(math.pi / 2)
        self.assertAlmostEqual(self.player.dir_x, 1.0)
        self.assertAlmostEqual(self.player.dir_y, 0.0)
        self.assertAlmostEqual(math.hypot(self.player.plane_x, self.player.plane_y), plane_length)
        self.player.rotate(2 * math.pi)
        self.assertAlmostEqual(self.player.dir_x, 1.0)
        self.assertAlmostEqual(self.player.dir_y, 0.0)

    def test_move_distance_scales_with_frame_time(self) -> None:
        self.player.move(self.scene, 1.0, 0.0, 0.3)
        self.assertAlmostEqual(self.player.y, 2.2)

    def test_wall_blocks_movement(self) -> None:
        self.player.move(self.scene, 1.0, 0.0, 3.0)
        self.assertAlmostEqual(self.player.y, 2.5)

    def test_player_slides_along_wall(self) -> None:
        self.player.x = 3.5
        self.player.move(self.scene, 1.0, 1.0, 0.8)
        self.assertAlmostEqual(self.player.x, 3.5)
        self.assertAlmostEqual(self.player.y, 1.7)

    def test_cardinal_rays_find_each_wall_side(self) -> None:
        rays = (
            (0.0, -1.0, "NO", 1),
            (0.0, 1.0, "SO", 1),
            (-1.0, 0.0, "WE", 0),
            (1.0, 0.0, "EA", 0),
        )
        for ray_x, ray_y, texture, side in rays:
            with self.subTest(texture=texture):
                hit = cast_ray(self.scene, self.player, ray_x, ray_y)
                self.assertEqual(hit.texture, texture)
                self.assertEqual(hit.side, side)
                self.assertAlmostEqual(hit.distance, 1.5)
                self.assertAlmostEqual(hit.wall_x, 0.5)

    def test_diagonal_ray_uses_perpendicular_distance(self) -> None:
        hit = cast_ray(self.scene, self.player, 0.5, -1.0)
        self.assertAlmostEqual(hit.distance, 1.5)
        self.assertAlmostEqual(hit.wall_x, 0.25)

    def test_straight_wall_has_same_distance_for_all_columns(self) -> None:
        left = cast_ray(self.scene, self.player, -0.5, -1.0)
        center = cast_ray(self.scene, self.player, 0.0, -1.0)
        right = cast_ray(self.scene, self.player, 0.5, -1.0)
        self.assertAlmostEqual(left.distance, center.distance)
        self.assertAlmostEqual(center.distance, right.distance)

    def test_wall_facing_uses_side_and_ray_sign(self) -> None:
        self.assertEqual(wall_facing(0, 1.0, 0.0), "EA")
        self.assertEqual(wall_facing(0, -1.0, 0.0), "WE")
        self.assertEqual(wall_facing(1, 0.0, 1.0), "SO")
        self.assertEqual(wall_facing(1, 0.0, -1.0), "NO")

    def test_texture_column_reflects_west_and_south(self) -> None:
        from cub3d.raycast import RayHit

        east = RayHit(1.0, 0, 0, 0, 0.25, "EA")
        west = RayHit(1.0, 0, 0, 0, 0.25, "WE")
        north = RayHit(1.0, 1, 0, 0, 0.25, "NO")
        south = RayHit(1.0, 1, 0, 0, 0.25, "SO")
        self.assertEqual(texture_x(east), 16)
        self.assertEqual(texture_x(west), 47)
        self.assertEqual(texture_x(north), 16)
        self.assertEqual(texture_x(south), 47)

    def test_ray_distance_is_positive(self) -> None:
        hit = cast_ray(self.scene, self.player, 0.0, -1.0)
        self.assertGreater(hit.distance, 0.0)


if __name__ == "__main__":
    unittest.main()
