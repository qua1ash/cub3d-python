from dataclasses import dataclass
import math

from cub3d.player import Player
from cub3d.scene import Scene


@dataclass(frozen=True)
class RayHit:
    distance: float
    side: int
    map_x: int
    map_y: int
    wall_x: float
    texture: str


def camera_x(screen_x: int, screen_width: int) -> float:
    return 2.0 * screen_x / screen_width - 1.0


def ray_direction(player: Player, camera: float) -> tuple[float, float]:
    return (
        player.dir_x + player.plane_x * camera,
        player.dir_y + player.plane_y * camera,
    )


def wall_facing(side: int, ray_x: float, ray_y: float) -> str:
    if side == 0:
        return "EA" if ray_x > 0 else "WE"
    return "SO" if ray_y > 0 else "NO"


def cast_ray(scene: Scene, player: Player, ray_x: float, ray_y: float) -> RayHit:
    map_x, map_y = int(player.x), int(player.y)
    delta_x = abs(1.0 / ray_x) if ray_x else math.inf
    delta_y = abs(1.0 / ray_y) if ray_y else math.inf

    if ray_x < 0:
        step_x = -1
        side_x = (player.x - map_x) * delta_x
    else:
        step_x = 1
        side_x = (map_x + 1.0 - player.x) * delta_x

    if ray_y < 0:
        step_y = -1
        side_y = (player.y - map_y) * delta_y
    else:
        step_y = 1
        side_y = (map_y + 1.0 - player.y) * delta_y

    side = 0
    for _ in range(2 * (scene.width + scene.height)):
        if side_x < side_y:
            side_x += delta_x
            map_x += step_x
            side = 0
        else:
            side_y += delta_y
            map_y += step_y
            side = 1

        if scene.is_wall(map_x, map_y):
            if side == 0:
                distance = side_x - delta_x
                hit = player.y + distance * ray_y
            else:
                distance = side_y - delta_y
                hit = player.x + distance * ray_x
            wall_x = hit - math.floor(hit)
            return RayHit(
                max(distance, 0.0001),
                side,
                map_x,
                map_y,
                wall_x,
                wall_facing(side, ray_x, ray_y),
            )

    raise RuntimeError("DDA не нашёл стену: карта не замкнута")


def texture_x(hit: RayHit, texture_size: int = 64) -> int:
    column = min(texture_size - 1, int(hit.wall_x * texture_size))
    if hit.texture in {"WE", "SO"}:
        return texture_size - 1 - column
    return column
