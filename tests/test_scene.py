"""Проверки парсера .cub без запуска окна игры."""

from pathlib import Path
import tempfile
import unittest

from cub3d.scene import SceneFormatError, parse_scene


ROOT = Path(__file__).resolve().parents[1]

HEADER = """NO north.png
SO south.png
WE west.png
EA east.png
F 60, 70, 80
C 150, 190, 230
"""
VALID_MAP = """11111
10001
10N01
10001
11111
"""


class SceneParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp_dir.name)
        for side in ("north", "south", "west", "east"):
            (self.folder / f"{side}.png").write_bytes(b"test texture")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write_scene(self, map_text: str = VALID_MAP, header: str = HEADER) -> Path:
        scene_path = self.folder / "scene.cub"
        scene_path.write_text(header + "\n" + map_text, encoding="utf-8")
        return scene_path

    def test_reads_colors_and_player_start(self) -> None:
        scene = parse_scene(self.write_scene())
        self.assertEqual(scene.floor_color, (60, 70, 80))
        self.assertEqual(scene.ceiling_color, (150, 190, 230))
        self.assertEqual((scene.player_x, scene.player_y), (2.5, 2.5))
        self.assertEqual(scene.direction, "N")

    def test_reads_four_texture_paths(self) -> None:
        scene = parse_scene(self.write_scene())
        self.assertEqual(set(scene.textures), {"NO", "SO", "WE", "EA"})
        self.assertTrue(all(texture.is_file() for texture in scene.textures.values()))

    def test_accepts_elements_in_another_order(self) -> None:
        header = """C 150,190,230
F 60,70,80
EA east.png
WE west.png
SO south.png
NO north.png
"""
        scene = parse_scene(self.write_scene(header=header))
        self.assertEqual(scene.direction, "N")

    def test_accepts_all_four_player_directions(self) -> None:
        for direction in "NSEW":
            map_text = f"11111\n10001\n10{direction}01\n10001\n11111\n"
            with self.subTest(direction=direction):
                scene = parse_scene(self.write_scene(map_text=map_text))
                self.assertEqual(scene.direction, direction)

    def test_scene_reports_walls_floor_and_outside_as_expected(self) -> None:
        scene = parse_scene(self.write_scene())
        self.assertTrue(scene.is_wall(0, 0))
        self.assertFalse(scene.is_wall(1, 1))
        self.assertFalse(scene.is_wall(2, 2))
        self.assertTrue(scene.is_wall(-1, 2))
        self.assertTrue(scene.is_wall(scene.width, 2))

    def test_rejects_duplicate_element(self) -> None:
        header = HEADER + "F 1,2,3\n"
        with self.assertRaisesRegex(SceneFormatError, "повторно"):
            parse_scene(self.write_scene(header=header))

    def test_rejects_color_outside_rgb_range(self) -> None:
        header = HEADER.replace("F 60, 70, 80", "F 256, 70, 80")
        with self.assertRaisesRegex(SceneFormatError, "от 0 до 255"):
            parse_scene(self.write_scene(header=header))

    def test_rejects_missing_player(self) -> None:
        map_text = "11111\n10001\n10001\n10001\n11111\n"
        with self.assertRaisesRegex(SceneFormatError, "ровно один раз"):
            parse_scene(self.write_scene(map_text=map_text))

    def test_rejects_two_players(self) -> None:
        map_text = "11111\n1N001\n10S01\n10001\n11111\n"
        with self.assertRaisesRegex(SceneFormatError, "ровно один раз"):
            parse_scene(self.write_scene(map_text=map_text))

    def test_rejects_open_map(self) -> None:
        map_text = "11111\n10001\n10N 1\n10001\n11111\n"
        with self.assertRaisesRegex(SceneFormatError, "не замкнута"):
            parse_scene(self.write_scene(map_text=map_text))

    def test_accepts_rows_of_different_lengths(self) -> None:
        map_text = "111111\n100001\n10N011\n11111\n111111\n"
        scene = parse_scene(self.write_scene(map_text=map_text))
        self.assertEqual(scene.width, 6)
        self.assertEqual(len(scene.grid[-2]), 6)
        self.assertEqual(scene.grid[-2][-1], " ")

    def test_rejects_empty_line_inside_map(self) -> None:
        map_text = "11111\n10001\n\n10N01\n10001\n11111\n"
        with self.assertRaisesRegex(SceneFormatError, "пустая строка внутри карты"):
            parse_scene(self.write_scene(map_text=map_text))

    def test_rejects_unknown_map_symbol(self) -> None:
        map_text = "11111\n10001\n10N21\n10001\n11111\n"
        with self.assertRaisesRegex(SceneFormatError, "недопустимый символ"):
            parse_scene(self.write_scene(map_text=map_text))

    def test_rejects_missing_texture(self) -> None:
        (self.folder / "north.png").unlink()
        with self.assertRaisesRegex(SceneFormatError, "текстура NO не найдена"):
            parse_scene(self.write_scene())

    def test_bad_map_examples_report_their_error(self) -> None:
        examples = {
            "bad_color.cub": "от 0 до 255",
            "bad_color_text.cub": "неверный цвет",
            "duplicate_element.cub": "указан повторно",
            "empty_line.cub": "пустая строка внутри карты",
            "invalid_symbol.cub": "недопустимый символ",
            "map_before_elements.cub": "перед картой не заданы элементы",
            "missing_ceiling.cub": "перед картой не заданы элементы",
            "missing_player.cub": "ровно один раз",
            "multiple_players.cub": "ровно один раз",
            "open_diagonal.cub": "не замкнута",
            "open_edge.cub": "не замкнута",
            "open_space.cub": "не замкнута",
        }
        for filename, message in examples.items():
            with self.subTest(filename=filename), self.assertRaisesRegex(
                SceneFormatError, message
            ):
                parse_scene(ROOT / "maps" / "bad" / filename)


if __name__ == "__main__":
    unittest.main()
