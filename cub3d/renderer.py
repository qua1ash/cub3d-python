from typing import Any

from cub3d.player import Player
from cub3d.raycast import camera_x, cast_ray, ray_direction
from cub3d.scene import CubError, Scene


def wall_span(screen_height: int, distance: float) -> tuple[int, int]:
    line_height = max(1, int(screen_height / max(distance, 0.0001)))
    top = max(0, (screen_height - line_height) // 2)
    bottom = min(screen_height, (screen_height + line_height) // 2)
    return top, bottom


def wall_color(side: int) -> tuple[int, int, int]:
    if side == 0:
        return 190, 190, 190
    if side == 1:
        return 140, 140, 140
    raise ValueError(f"неизвестная сторона стены: {side}")


def render_frame(screen: Any, scene: Scene, player: Player) -> None:
    import pygame

    width, height = screen.get_size()
    screen.fill(scene.floor_color)
    pygame.draw.rect(screen, scene.ceiling_color, (0, 0, width, height // 2))
    for x in range(width):
        ray_x, ray_y = ray_direction(player, camera_x(x, width))
        hit = cast_ray(scene, player, ray_x, ray_y)
        top, bottom = wall_span(height, hit.distance)
        pygame.draw.line(screen, wall_color(hit.side), (x, top), (x, bottom - 1))


def run_game(scene: Scene) -> None:
    try:
        import pygame
    except ImportError as exc:
        raise CubError("Установите зависимости командой: python -m pip install -r requirements.txt") from exc

    try:
        pygame.init()
        screen = pygame.display.set_mode((960, 600))
        pygame.display.set_caption("cub3D на Python")
        player = Player.from_scene(scene)
        clock = pygame.time.Clock()
        running = True
        while running:
            dt = min(clock.tick(60) / 1000.0, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    running = False
            keys = pygame.key.get_pressed()
            forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
            sideways = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
            player.move(scene, forward, sideways, 3.0 * dt)
            turn = float(keys[pygame.K_RIGHT]) - float(keys[pygame.K_LEFT])
            player.rotate(turn * 2.0 * dt)
            render_frame(screen, scene, player)
            pygame.display.flip()
    except pygame.error as exc:
        raise CubError(str(exc)) from exc
    finally:
        pygame.quit()
