import math
import sys
import pygame

# AMNA'S OPEN WORLD
# A first-person, 3D-style raycasting adventure made with Pygame.

pygame.init()
pygame.display.set_caption("AMNA'S OPEN WORLD")
WIDTH, HEIGHT = 960, 600
VIEW_W, VIEW_H = 640, 400
screen = pygame.display.set_mode((WIDTH, HEIGHT))
view = pygame.Surface((VIEW_W, VIEW_H))
clock = pygame.time.Clock()

FOV = math.radians(66)
HALF_FOV = FOV / 2
MAX_DEPTH = 24
PLAYER_SPEED = 3.0
TURN_SPEED = 1.9
FOCAL = VIEW_W / (2 * math.tan(HALF_FOV))
STRIP = 2

# Build a roomy world with boundaries and scattered ruins/trees.
MAP_W = MAP_H = 22
world = [[0 for _ in range(MAP_W)] for _ in range(MAP_H)]
for y in range(MAP_H):
    for x in range(MAP_W):
        if x == 0 or y == 0 or x == MAP_W - 1 or y == MAP_H - 1:
            world[y][x] = 1

# Small obstacle clusters leave plenty of space to explore.
obstacles = [
    (5, 4, 2, 4), (10, 3, 1, 5), (14, 5, 4, 1),
    (4, 11, 1, 4), (8, 10, 4, 1), (14, 10, 2, 3),
    (17, 14, 2, 4), (7, 16, 4, 1), (11, 18, 4, 1),
    (3, 7, 1, 2), (19, 8, 1, 3)
]
for ox, oy, ow, oh in obstacles:
    for yy in range(oy, oy + oh):
        for xx in range(ox, ox + ow):
            world[yy][xx] = 1

player_x, player_y = 2.5, 2.5
player_angle = 0.25

coin_positions = [
    [7.5, 2.5], [12.5, 2.5], [18.5, 3.5],
    [3.5, 9.5], [8.5, 7.5], [12.5, 8.5],
    [18.5, 11.5], [2.5, 15.5], [6.5, 14.5],
    [12.5, 14.5], [15.5, 17.5], [19.5, 19.5]
]
coins = [c[:] for c in coin_positions]
total_coins = len(coins)
collected = 0
font = pygame.font.SysFont("consolas", 22, bold=True)
small_font = pygame.font.SysFont("consolas", 15, bold=True)
big_font = pygame.font.SysFont("consolas", 42, bold=True)
game_won = False


def is_wall(x, y):
    ix, iy = int(x), int(y)
    if ix < 0 or iy < 0 or ix >= MAP_W or iy >= MAP_H:
        return True
    return world[iy][ix] == 1


def move_player(dx, dy):
    global player_x, player_y
    # Separate axis collision makes it possible to slide along walls.
    radius = 0.20
    if not is_wall(player_x + dx + math.copysign(radius, dx or 1), player_y):
        player_x += dx
    if not is_wall(player_x, player_y + dy + math.copysign(radius, dy or 1)):
        player_y += dy


def cast_ray(angle):
    ray_dx = math.cos(angle)
    ray_dy = math.sin(angle)
    map_x, map_y = int(player_x), int(player_y)

    delta_x = abs(1 / ray_dx) if ray_dx else 1e30
    delta_y = abs(1 / ray_dy) if ray_dy else 1e30

    if ray_dx < 0:
        step_x = -1
        side_x = (player_x - map_x) * delta_x
    else:
        step_x = 1
        side_x = (map_x + 1.0 - player_x) * delta_x

    if ray_dy < 0:
        step_y = -1
        side_y = (player_y - map_y) * delta_y
    else:
        step_y = 1
        side_y = (map_y + 1.0 - player_y) * delta_y

    hit_side = 0
    for _ in range(80):
        if side_x < side_y:
            side_x += delta_x
            map_x += step_x
            hit_side = 0
        else:
            side_y += delta_y
            map_y += step_y
            hit_side = 1
        if map_x < 0 or map_y < 0 or map_x >= MAP_W or map_y >= MAP_H:
            break
        if world[map_y][map_x] == 1:
            break

    if hit_side == 0:
        distance = (map_x - player_x + (1 - step_x) / 2) / (ray_dx or 1e-9)
        wall_u = player_y + distance * ray_dy
    else:
        distance = (map_y - player_y + (1 - step_y) / 2) / (ray_dy or 1e-9)
        wall_u = player_x + distance * ray_dx

    return max(0.001, distance), wall_u % 1, hit_side


def draw_world():
    # Sky and ground.
    view.fill((13, 18, 45))
    pygame.draw.rect(view, (27, 37, 66), (0, VIEW_H // 2 - 2, VIEW_W, 4))
    for y in range(VIEW_H // 2 + 2, VIEW_H):
        t = (y - VIEW_H / 2) / (VIEW_H / 2)
        shade = int(35 + 42 * t)
        pygame.draw.line(view, (12, shade, 31), (0, y), (VIEW_W, y))

    depth_buffer = [MAX_DEPTH] * VIEW_W
    for x in range(0, VIEW_W, STRIP):
        ray_angle = player_angle - HALF_FOV + (x / VIEW_W) * FOV
        distance, wall_u, side = cast_ray(ray_angle)
        corrected = max(0.05, distance * math.cos(ray_angle - player_angle))
        depth_buffer[x:x + STRIP] = [corrected] * STRIP

        wall_height = min(VIEW_H * 2, int(FOCAL / corrected))
        top = VIEW_H // 2 - wall_height // 2
        # A subtle stone pattern gives the walls a game-like texture.
        texture_band = int(wall_u * 10) % 2
        brightness = max(48, 210 - int(corrected * 11))
        if side:
            brightness = int(brightness * 0.72)
        if texture_band:
            color = (int(brightness * 0.48), int(brightness * 0.58), int(brightness * 0.92))
        else:
            color = (int(brightness * 0.38), int(brightness * 0.48), int(brightness * 0.82))
        pygame.draw.rect(view, color, (x, top, STRIP + 1, wall_height))
        pygame.draw.line(view, (int(color[0] * 0.65), int(color[1] * 0.7), color[2]),
                         (x, top), (x, top + wall_height), 1)

    # Draw collectible coins as camera-facing glowing sprites.
    projected = []
    forward_x, forward_y = math.cos(player_angle), math.sin(player_angle)
    right_x, right_y = -math.sin(player_angle), math.cos(player_angle)
    for coin in coins:
        dx, dy = coin[0] - player_x, coin[1] - player_y
        depth = dx * forward_x + dy * forward_y
        lateral = dx * right_x + dy * right_y
        if depth > 0.18:
            sx = int(VIEW_W / 2 + (lateral / depth) * FOCAL)
            size = max(3, min(90, int(FOCAL * 0.22 / depth)))
            projected.append((depth, sx, size))

    for depth, sx, size in sorted(projected, reverse=True):
        if 0 <= sx < VIEW_W:
            sy = VIEW_H // 2
            if depth < depth_buffer[min(VIEW_W - 1, max(0, sx))] + 0.15:
                pygame.draw.circle(view, (80, 54, 12), (sx, sy), size + 3)
                pygame.draw.circle(view, (255, 205, 40), (sx, sy), size)
                pygame.draw.circle(view, (255, 245, 160), (sx - size // 3, sy - size // 3), max(2, size // 3))
                pygame.draw.circle(view, (180, 105, 10), (sx, sy), size, 2)

    # Tiny crosshair.
    pygame.draw.line(view, (210, 245, 255), (VIEW_W // 2 - 7, VIEW_H // 2),
                     (VIEW_W // 2 + 7, VIEW_H // 2), 1)
    pygame.draw.line(view, (210, 245, 255), (VIEW_W // 2, VIEW_H // 2 - 7),
                     (VIEW_W // 2, VIEW_H // 2 + 7), 1)


def draw_minimap():
    scale = 6
    pad = 12
    mw, mh = MAP_W * scale, MAP_H * scale
    surface = pygame.Surface((mw + 8, mh + 8), pygame.SRCALPHA)
    surface.fill((5, 10, 25, 190))
    for y in range(MAP_H):
        for x in range(MAP_W):
            if world[y][x]:
                pygame.draw.rect(surface, (105, 115, 170), (4 + x * scale, 4 + y * scale, scale - 1, scale - 1))
    for coin in coins:
        pygame.draw.circle(surface, (255, 210, 55),
                           (4 + int(coin[0] * scale), 4 + int(coin[1] * scale)), 2)
    px, py = 4 + int(player_x * scale), 4 + int(player_y * scale)
    pygame.draw.circle(surface, (80, 240, 255), (px, py), 3)
    pygame.draw.line(surface, (80, 240, 255), (px, py),
                     (px + int(math.cos(player_angle) * 9), py + int(math.sin(player_angle) * 9)), 2)
    screen.blit(surface, (WIDTH - mw - pad - 8, pad))


def draw_hud():
    label = font.render(f"COINS  {collected:02d} / {total_coins:02d}", True, (255, 225, 105))
    screen.blit(label, (22, 18))
    hint = small_font.render("WASD: MOVE   ARROWS: TURN   ESC: QUIT", True, (205, 220, 245))
    screen.blit(hint, (22, HEIGHT - 30))
    draw_minimap()


def main():
    global player_angle, collected, game_won
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.04)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        keys = pygame.key.get_pressed()
        if not game_won:
            turn = 0
            if keys[pygame.K_LEFT]:
                turn -= 1
            if keys[pygame.K_RIGHT]:
                turn += 1
            player_angle += turn * TURN_SPEED * dt

            forward = 0
            strafe = 0
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                forward += 1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                forward -= 1
            if keys[pygame.K_a]:
                strafe -= 1
            if keys[pygame.K_d]:
                strafe += 1

            length = math.hypot(forward, strafe)
            if length:
                forward /= length
                strafe /= length
                dx = (math.cos(player_angle) * forward - math.sin(player_angle) * strafe) * PLAYER_SPEED * dt
                dy = (math.sin(player_angle) * forward + math.cos(player_angle) * strafe) * PLAYER_SPEED * dt
                move_player(dx, dy)

            for coin in coins[:]:
                if math.hypot(coin[0] - player_x, coin[1] - player_y) < 0.48:
                    coins.remove(coin)
                    collected += 1
            if collected == total_coins:
                game_won = True

        draw_world()
        pygame.transform.scale(view, (WIDTH, HEIGHT), screen)
        draw_hud()

        if game_won:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((5, 8, 25, 190))
            screen.blit(overlay, (0, 0))
            title = big_font.render("WORLD CLEARED!", True, (255, 220, 90))
            subtitle = font.render("You collected every coin. Amazing quest!", True, (220, 240, 255))
            again = small_font.render("Press ESC to leave the game", True, (160, 210, 235))
            screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 45)))
            screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 8)))
            screen.blit(again, again.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 48)))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
