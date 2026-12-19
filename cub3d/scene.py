from dataclasses import dataclass
from pathlib import Path
from typing import cast


class CubError(Exception):
    """Базовая ошибка игры."""


class SceneFormatError(CubError):
    """Ошибка содержимого файла сцены."""

 
@dataclass(frozen=True)
class Scene:
    """Проверенная карта и её настройки."""

    grid: tuple[str, ...]
    width: int
    height: int
    player_x: float
    player_y: float
    direction: str
    floor_color: tuple[int, int, int]
    ceiling_color: tuple[int, int, int]
    textures: dict[str, Path]

    def is_wall(self, x: int, y: int) -> bool:
        """Считать стеной границы карты, пробелы и клетки со стеной."""
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return True
        return self.grid[y][x] in {"1", " "}


def _parse_color(value: str, line_number: int) -> tuple[int, int, int]:
    """Разобрать RGB-цвет из трёх десятичных чисел."""
    try:
        channels = [int(part.strip()) for part in value.split(",")]
    except ValueError as exc:
        raise SceneFormatError(f"строка {line_number}: неверный цвет {value!r}") from exc
    if len(channels) != 3 or any(channel < 0 or channel > 255 for channel in channels):
        raise SceneFormatError(
            f"строка {line_number}: цвет должен содержать три числа от 0 до 255"
        )
    return channels[0], channels[1], channels[2]


def parse_scene(filename: str | Path) -> Scene:
    """Прочитать файл .cub и проверить параметры, карту и текстуры."""
    path = Path(filename)
    lines = path.read_text(encoding="utf-8").splitlines()
    required = {"NO", "SO", "WE", "EA", "F", "C"}
    values: dict[str, str | tuple[int, int, int]] = {}
    map_start = -1

    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped:
            continue
        parts = stripped.split(maxsplit=1)
        key = parts[0]
        if key in required:
            if key in values:
                raise SceneFormatError(f"строка {index + 1}: элемент {key} указан повторно")
            if len(parts) != 2 or not parts[1].strip():
                raise SceneFormatError(f"строка {index + 1}: отсутствует значение {key}")
            value = parts[1].strip()
            values[key] = _parse_color(value, index + 1) if key in {"F", "C"} else value
            continue

        if all(char in " 10NSEW" for char in raw) and any(
            char in "10NSEW" for char in raw
        ):
            missing = required - values.keys()
            if missing:
                names = ", ".join(sorted(missing))
                raise SceneFormatError(
                    f"строка {index + 1}: перед картой не заданы элементы: {names}"
                )
            map_start = index
            break
        raise SceneFormatError(f"строка {index + 1}: неизвестный элемент {key!r}")

    missing = required - values.keys()
    if missing:
        names = ", ".join(sorted(missing))
        raise SceneFormatError(f"не заданы элементы: {names}")
    if map_start < 0:
        raise SceneFormatError("карта отсутствует")

    map_lines: list[str] = []
    for line_number, raw in enumerate(lines[map_start:], start=map_start + 1):
        if not raw.strip():
            if all(not line.strip() for line in lines[line_number:]):
                break
            raise SceneFormatError(f"строка {line_number}: пустая строка внутри карты")
        for column, char in enumerate(raw, start=1):
            if char not in " 10NSEW":
                raise SceneFormatError(
                    f"строка {line_number}, колонка {column}: недопустимый символ {char!r}"
                )
        map_lines.append(raw)

    if not map_lines:
        raise SceneFormatError("карта отсутствует")
    width = max(len(row) for row in map_lines)
    grid = tuple(row.ljust(width) for row in map_lines)
    starts = [
        (x, y, char)
        for y, row in enumerate(grid)
        for x, char in enumerate(row)
        if char in "NSEW"
    ]
    if len(starts) != 1:
        raise SceneFormatError(f"игрок должен быть задан ровно один раз (найдено: {len(starts)})")
    player_cell_x, player_cell_y, direction = starts[0]
    _validate_closed_map(grid)

    textures: dict[str, Path] = {}
    for side in ("NO", "SO", "WE", "EA"):
        texture_path = Path(str(values[side]))
        if not texture_path.is_absolute() and not texture_path.is_file():
            texture_path = path.parent / texture_path
        if not texture_path.is_file():
            raise SceneFormatError(f"текстура {side} не найдена: {values[side]}")
        textures[side] = texture_path

    floor_color = cast(tuple[int, int, int], values["F"])
    ceiling_color = cast(tuple[int, int, int], values["C"])
    return Scene(
        grid=grid,
        width=width,
        height=len(grid),
        player_x=player_cell_x + 0.5,
        player_y=player_cell_y + 0.5,
        direction=direction,
        floor_color=floor_color,
        ceiling_color=ceiling_color,
        textures=textures,
    )


def _validate_closed_map(grid: tuple[str, ...]) -> None:
    """Каждый пол и стартовая клетка должны быть окружены без пустот."""
    height = len(grid)
    width = len(grid[0])
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell not in "0NSEW":
                continue
            if x == 0 or y == 0 or x == width - 1 or y == height - 1:
                raise SceneFormatError(
                    f"карта не замкнута: клетка в строке {y + 1}, колонке {x + 1} лежит на краю"
                )
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if grid[y + dy][x + dx] == " ":
                        raise SceneFormatError(
                            f"карта не замкнута: клетка в строке {y + 1}, "
                            f"колонке {x + 1} граничит с пустотой"
                        )
