import time
from pathlib import Path
from typing import Any

from cub3d.player import Player
from cub3d.raycast import camera_x, cast_ray, ray_direction, texture_x
from cub3d.scene import CubError, Scene

MOUSE_SENSITIVITY = 0.003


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


def minimap_cell_size(map_width: int, map_height: int) -> int:
    if map_width < 1 or map_height < 1:
        raise ValueError("размер карты должен быть положительным")
    return max(2, min(14, 220 // map_width, 180 // map_height))


def mouse_turn(mouse_delta_x: int) -> float:
    return mouse_delta_x * MOUSE_SENSITIVITY


def draw_minimap(screen: Any, scene: Scene, player: Player) -> None:
    import pygame

    screen_width, _ = screen.get_size()
    cell_size = minimap_cell_size(scene.width, scene.height)
    map_width = scene.width * cell_size
    map_height = scene.height * cell_size
    padding = 8
    left = screen_width - map_width - padding * 2 - 12
    top = 12
    map_left = left + padding
    map_top = top + padding
    panel = pygame.Rect(left, top, map_width + padding * 2, map_height + padding * 2)
    pygame.draw.rect(screen, (24, 24, 24), panel)
    pygame.draw.rect(screen, (210, 210, 210), panel, 1)

    for y, row in enumerate(scene.grid):
        for x, cell in enumerate(row):
            if cell == " ":
                continue
            color = (90, 90, 90) if cell == "1" else (185, 185, 185)
            rect = pygame.Rect(
                map_left + x * cell_size,
                map_top + y * cell_size,
                cell_size,
                cell_size,
            )
            pygame.draw.rect(screen, color, rect)

    player_pos = (map_left + int(player.x * cell_size), map_top + int(player.y * cell_size))
    for camera in (-1.0, 1.0):
        ray_x, ray_y = ray_direction(player, camera)
        hit = cast_ray(scene, player, ray_x, ray_y)
        endpoint = (
            map_left + int((player.x + ray_x * hit.distance) * cell_size),
            map_top + int((player.y + ray_y * hit.distance) * cell_size),
        )
        pygame.draw.line(screen, (240, 210, 80), player_pos, endpoint, 1)

    pygame.draw.line(
        screen,
        (230, 70, 70),
        player_pos,
        (
            player_pos[0] + int(player.dir_x * cell_size * 0.6),
            player_pos[1] + int(player.dir_y * cell_size * 0.6),
        ),
        2,
    )
    pygame.draw.circle(screen, (230, 70, 70), player_pos, max(2, cell_size // 4))


def run_game(scene: Scene) -> None:
    try:
        import pygame
    except ImportError as exc:
        raise CubError("Установите зависимости командой: python -m pip install -r requirements.txt") from exc

    mouse_grabbed = False
    try:
        pygame.init()
        screen = pygame.display.set_mode((960, 600))
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)
        mouse_grabbed = True
        pygame.display.set_caption("cub3D на Python")
        player = Player.from_scene(scene)
        textures = load_textures(scene)
        clock = pygame.time.Clock()
        running = True
        show_minimap = True
        last_title_update = time.perf_counter()
        while running:
            dt = min(clock.tick(60) / 1000.0, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                    show_minimap = not show_minimap
            keys = pygame.key.get_pressed()
            forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
            sideways = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
            player.move(scene, forward, sideways, 3.0 * dt)
            turn = float(keys[pygame.K_RIGHT]) - float(keys[pygame.K_LEFT])
            mouse_delta_x, _ = pygame.mouse.get_rel()
            player.rotate(turn * 2.0 * dt + mouse_turn(mouse_delta_x))
            render_start = time.perf_counter()
            render_frame(screen, scene, player, textures)
            if show_minimap:
                draw_minimap(screen, scene, player)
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
        if mouse_grabbed:
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
        pygame.quit()
