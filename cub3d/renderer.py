import time
from pathlib import Path
from typing import Any

from cub3d.player import Player
from cub3d.raycast import camera_x, cast_ray, ray_direction, texture_x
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


def texture_rows(
    screen_height: int,
    line_height: int,
    top: int,
    bottom: int,
    texture_height: int = 64,
) -> tuple[int, int]:
    wall_top = (screen_height - line_height) // 2
    source_top = int(max(0, top - wall_top) * texture_height / line_height)
    source_bottom = min(
        texture_height,
        source_top + max(1, int((bottom - top) * texture_height / line_height)),
    )
    return source_top, source_bottom


def load_textures(scene: Scene) -> dict[str, list[Any]]:
    import pygame

    textures: dict[str, list[Any]] = {}
    for side, path in scene.textures.items():
        image = pygame.image.load(str(Path(path))).convert()
        if image.get_size() != (64, 64):
            image = pygame.transform.scale(image, (64, 64))
        textures[side] = [image.subsurface((x, 0, 1, 64)).copy() for x in range(64)]
    return textures


def render_frame(
    screen: Any,
    scene: Scene,
    player: Player,
    textures: dict[str, list[Any]],
) -> None:
    import pygame

    width, height = screen.get_size()
    screen.fill(scene.floor_color)
    pygame.draw.rect(screen, scene.ceiling_color, (0, 0, width, height // 2))
    for x in range(width):
        ray_x, ray_y = ray_direction(player, camera_x(x, width))
        hit = cast_ray(scene, player, ray_x, ray_y)
        line_height = max(1, int(height / hit.distance))
        top, bottom = wall_span(height, hit.distance)
        visible_height = bottom - top
        source_top, source_bottom = texture_rows(
            height, line_height, top, bottom, textures[hit.texture][0].get_height()
        )
        column = textures[hit.texture][texture_x(hit)]
        source = column.subsurface((0, source_top, 1, max(1, source_bottom - source_top)))
        scaled = pygame.transform.scale(source, (1, visible_height))
        screen.blit(scaled, (x, top))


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
        textures = load_textures(scene)
        clock = pygame.time.Clock()
        running = True
        last_title_update = time.perf_counter()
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
            render_start = time.perf_counter()
            render_frame(screen, scene, player, textures)
            render_ms = (time.perf_counter() - render_start) * 1000.0
            pygame.display.flip()
            now = time.perf_counter()
            if now - last_title_update >= 1.0:
                pygame.display.set_caption(
                    f"cub3D на Python — {clock.get_fps():.0f} FPS, рендер {render_ms:.1f} мс"
                )
                last_title_update = now
    except pygame.error as exc:
        raise CubError(str(exc)) from exc
    finally:
        pygame.quit()
