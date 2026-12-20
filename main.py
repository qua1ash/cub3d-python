import sys

from cub3d.renderer import run_game
from cub3d.scene import CubError, parse_scene


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Использование: python main.py <файл.cub>", file=sys.stderr)
        return 2
    try:
        run_game(parse_scene(args[0]))
    except (OSError, CubError) as exc:
        print(f"Error\n{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
