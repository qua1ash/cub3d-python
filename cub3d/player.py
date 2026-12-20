from dataclasses import dataclass
import math

from cub3d.scene import Scene


PLANE_LENGTH = math.tan(math.radians(33))
START_DIRECTIONS = {
    "N": (0.0, -1.0),
    "S": (0.0, 1.0),
    "E": (1.0, 0.0),
    "W": (-1.0, 0.0),
}


@dataclass
class Player:
    x: float
    y: float
    dir_x: float
    dir_y: float
    plane_x: float
    plane_y: float

    @classmethod
    def from_scene(cls, scene: Scene) -> "Player":
        dir_x, dir_y = START_DIRECTIONS[scene.direction]
        return cls(
            scene.player_x,
            scene.player_y,
            dir_x,
            dir_y,
            -dir_y * PLANE_LENGTH,
            dir_x * PLANE_LENGTH,
        )

    def rotate(self, angle: float) -> None:
        cosine = math.cos(angle)
        sine = math.sin(angle)
        old_dir_x, old_dir_y = self.dir_x, self.dir_y
        old_plane_x, old_plane_y = self.plane_x, self.plane_y
        self.dir_x = old_dir_x * cosine - old_dir_y * sine
        self.dir_y = old_dir_x * sine + old_dir_y * cosine
        self.plane_x = old_plane_x * cosine - old_plane_y * sine
        self.plane_y = old_plane_x * sine + old_plane_y * cosine

    def move(
        self,
        scene: Scene,
        forward: float,
        sideways: float,
        distance: float,
        radius: float = 0.2,
    ) -> None:
        right_x, right_y = -self.dir_y, self.dir_x
        dx = (self.dir_x * forward + right_x * sideways) * distance
        dy = (self.dir_y * forward + right_y * sideways) * distance
        if dx and not scene.is_wall(
            int(self.x + dx + math.copysign(radius, dx)), int(self.y)
        ):
            self.x += dx
        if dy and not scene.is_wall(
            int(self.x), int(self.y + dy + math.copysign(radius, dy))
        ):
            self.y += dy
