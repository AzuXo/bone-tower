"""Top-down overworld: tile rendering, player movement, encounter logic."""
import random
import pygame
from maps import (FLOOR_GRIDS, MAP_W, MAP_H, NUM_FLOORS,
                  TILE_FLOOR, TILE_WALL, TILE_GRASS,
                  TILE_STAIRS_DOWN, TILE_STAIRS_UP,
                  TILE_CHEST, TILE_SHOP, TILE_REST,
                  player_start, is_walkable, tile_at)
from data import FLOOR_ENEMIES, FLOOR_CHESTS, ITEMS
from entities import Enemy
from sprites import draw_overworld_enemy
import hud

TILE   = 32       # tile size in pixels
HUD_H  = hud.HUD_H

FLOOR_NAMES = ["The Damp Cellar", "The Bone Halls", "The Dragon's Roost"]

# Tile colors
C_WALL   = (40,  33,  26)
C_FLOOR  = (62,  52,  42)
C_GRASS  = (45,  72,  38)
C_STAIR  = (201, 162, 39)
C_CHEST  = (180, 140, 50)
C_SHOP   = (80,  130, 180)
C_REST   = (160, 90,  200)
C_BORDER = (30,  24,  18)
C_PLAYER = (220, 210, 180)
C_ACCENT = (201, 162, 39)
C_MSG    = (232, 224, 208)
C_MUTED  = (120, 108, 90)

GRASS_ENCOUNTER_CHANCE = 0.20   # 20% per grass step
MOVE_DELAY = 140                # ms between steps


class MapEnemy:
    def __init__(self, tx, ty, enemy_id):
        self.tx = tx
        self.ty = ty
        self.enemy_id = enemy_id
        self.defeated = False


class WorldScreen:
    def __init__(self, surf, player, floor=0, px=None, py=None,
                 defeated=None):
        self.surf   = surf
        self.player = player
        self.floor  = floor

        sx, sy = player_start(floor)
        self.px = px if px is not None else sx
        self.py = py if py is not None else sy

        # Viewport dimensions
        self.vw = surf.get_width()
        self.vh = surf.get_height() - HUD_H

        # Camera offset (top-left tile in view)
        self.cam_x = 0
        self.cam_y = 0

        self._load_floor(floor, defeated)

        self.move_timer = 0
        self.message    = ""
        self.msg_timer  = 0
        self.chest_taken = [False] * NUM_FLOORS
        self.shop_open   = False
        self.shop_items  = []

        # Restore defeated state
        if defeated:
            for fi, floor_list in enumerate(defeated):
                for ei, is_defeated in enumerate(floor_list):
                    if is_defeated and fi < len(self._all_enemies):
                        self._all_enemies[fi][ei].defeated = True

    def _load_floor(self, floor_idx, defeated=None):
        self.floor = floor_idx
        spawns = FLOOR_ENEMIES[floor_idx]
        self._all_enemies = []
        for fi in range(NUM_FLOORS):
            self._all_enemies.append(
                [MapEnemy(tx, ty, eid) for tx, ty, eid in FLOOR_ENEMIES[fi]])
        # Current floor enemies
        self.enemies = self._all_enemies[floor_idx]

    def _current_enemies(self):
        return self._all_enemies[self.floor]

    def defeated_state(self):
        return [[e.defeated for e in floor_list]
                for floor_list in self._all_enemies]

    def _clamp_camera(self):
        max_cx = max(0, MAP_W * TILE - self.vw)
        max_cy = max(0, MAP_H * TILE - self.vh)
        self.cam_x = max(0, min(self.cam_x, max_cx))
        self.cam_y = max(0, min(self.cam_y, max_cy))

    def _center_camera(self):
        self.cam_x = self.px * TILE - self.vw // 2 + TILE // 2
        self.cam_y = self.py * TILE - self.vh // 2 + TILE // 2
        self._clamp_camera()

    def _show_msg(self, text, duration=2500):
        self.message   = text
        self.msg_timer = duration

    # ── input ────────────────────────────────────────────────────────────

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_i:
                return ("inventory",)
        return None

    def update(self, dt, keys):
        self.move_timer = max(0, self.move_timer - dt)
        if self.msg_timer > 0:
            self.msg_timer -= dt

        if self.move_timer > 0:
            return None

        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx = 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy = -1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy = 1

        if dx == 0 and dy == 0:
            return None

        nx, ny = self.px + dx, self.py + dy

        # Check enemy collision first
        for e in self._current_enemies():
            if not e.defeated and e.tx == nx and e.ty == ny:
                self.move_timer = MOVE_DELAY
                return ("combat", e)

        if not is_walkable(self.floor, nx, ny):
            return None

        self.px, self.py = nx, ny
        self.move_timer = MOVE_DELAY
        self._center_camera()

        return self._handle_tile(nx, ny)

    def _handle_tile(self, tx, ty):
        t = tile_at(self.floor, tx, ty)

        if t == TILE_GRASS:
            if random.random() < GRASS_ENCOUNTER_CHANCE:
                # Pick a random non-boss enemy for this floor
                pool = [(x, y, eid) for (x, y, eid) in FLOOR_ENEMIES[self.floor]
                        if not eid.endswith("_king") and eid not in
                        ("bone_lord", "dragon", "goblin_king")]
                if pool:
                    _, _, eid = random.choice(pool)
                    # Make a temporary MapEnemy not on the map
                    temp = MapEnemy(tx, ty, eid)
                    temp.defeated = True   # won't respawn after fight
                    return ("combat_random", temp)

        elif t == TILE_STAIRS_DOWN:
            if self.floor + 1 < NUM_FLOORS:
                return ("next_floor",)
            else:
                self._show_msg("You have reached the top.")

        elif t == TILE_STAIRS_UP:
            if self.floor > 0:
                return ("prev_floor",)

        elif t == TILE_CHEST:
            if not self.chest_taken[self.floor]:
                item_id = FLOOR_CHESTS[self.floor]
                self.player.add_item(item_id)
                self.chest_taken[self.floor] = True
                self._show_msg(f"Found: {ITEMS[item_id]['name']}!")

        elif t == TILE_SHOP:
            return ("shop",)

        elif t == TILE_REST:
            healed = self.player.heal(self.player.max_hp)
            if healed:
                self._show_msg(f"You rest at the shrine. +{healed} HP.")
            else:
                self._show_msg("You are already at full health.")

        return None

    def enemy_defeated(self, map_enemy):
        map_enemy.defeated = True

    def go_to_floor(self, new_floor, from_stairs):
        self.floor = new_floor
        sx, sy = player_start(new_floor)
        if from_stairs == "up":
            # Find stairs down tile as entry
            for y in range(MAP_H):
                for x in range(MAP_W):
                    if tile_at(new_floor, x, y) == TILE_STAIRS_DOWN:
                        sx, sy = x, y - 1
                        break
        elif from_stairs == "down":
            for y in range(MAP_H):
                for x in range(MAP_W):
                    if tile_at(new_floor, x, y) == TILE_STAIRS_UP:
                        sx, sy = x, y + 1
                        break
        self.px, self.py = sx, sy
        self.enemies = self._all_enemies[new_floor]
        self._center_camera()

    # ── draw ─────────────────────────────────────────────────────────────

    def draw(self):
        grid = FLOOR_GRIDS[self.floor]
        self._center_camera()

        # Tile colors lookup
        TCOL = {
            TILE_FLOOR:       C_FLOOR,
            TILE_WALL:        C_WALL,
            TILE_GRASS:       C_GRASS,
            TILE_STAIRS_DOWN: C_STAIR,
            TILE_STAIRS_UP:   C_STAIR,
            TILE_CHEST:       C_CHEST,
            TILE_SHOP:        C_SHOP,
            TILE_REST:        C_REST,
        }

        # Visible tile range
        start_tx = max(0, self.cam_x // TILE)
        start_ty = max(0, self.cam_y // TILE)
        end_tx   = min(MAP_W, start_tx + self.vw // TILE + 2)
        end_ty   = min(MAP_H, start_ty + self.vh // TILE + 2)

        for ty in range(start_ty, end_ty):
            for tx in range(start_tx, end_tx):
                t = grid[ty][tx]
                color = TCOL.get(t, C_WALL)
                sx = tx * TILE - self.cam_x
                sy = ty * TILE - self.cam_y
                pygame.draw.rect(self.surf, color, (sx, sy, TILE, TILE))

                # Tile border (subtle)
                if t != TILE_WALL:
                    pygame.draw.rect(self.surf, C_BORDER, (sx, sy, TILE, TILE), 1)

                # Icons on special tiles
                if t == TILE_STAIRS_DOWN:
                    self._draw_text("▼", sx + 10, sy + 8, C_ACCENT, small=True)
                elif t == TILE_STAIRS_UP:
                    self._draw_text("▲", sx + 10, sy + 8, C_ACCENT, small=True)
                elif t == TILE_CHEST:
                    self._draw_text("C", sx + 10, sy + 8, C_ACCENT)
                elif t == TILE_SHOP:
                    self._draw_text("$", sx + 10, sy + 8, C_SHOP)
                elif t == TILE_REST:
                    self._draw_text("+", sx + 10, sy + 8, C_REST)

        # Draw enemies
        for e in self._current_enemies():
            if e.defeated:
                continue
            sx = e.tx * TILE - self.cam_x + 2
            sy = e.ty * TILE - self.cam_y + 2
            if -TILE < sx < self.vw and -TILE < sy < self.vh:
                draw_overworld_enemy(self.surf, e.enemy_id, sx, sy, size=28)

        # Draw player
        px_s = self.px * TILE - self.cam_x
        py_s = self.py * TILE - self.cam_y
        # Shadow
        pygame.draw.ellipse(self.surf, (20, 16, 12),
                            (px_s + 6, py_s + 24, 20, 8))
        # Body
        pygame.draw.rect(self.surf, C_PLAYER,
                         (px_s + 8, py_s + 10, 16, 16), border_radius=3)
        # Head
        pygame.draw.circle(self.surf, C_PLAYER, (px_s + 16, py_s + 8), 7)
        # Eyes
        pygame.draw.circle(self.surf, (40, 32, 24), (px_s + 13, py_s + 7), 2)
        pygame.draw.circle(self.surf, (40, 32, 24), (px_s + 19, py_s + 7), 2)

        # On-screen message
        if self.msg_timer > 0:
            font = pygame.font.SysFont("consolas", 14, bold=True)
            ms = font.render(self.message, True, C_MSG)
            bw, bh = ms.get_width() + 20, ms.get_height() + 10
            bx = self.surf.get_width() // 2 - bw // 2
            by = self.vh - 60
            pygame.draw.rect(self.surf, (20, 16, 12, 200), (bx, by, bw, bh), border_radius=4)
            pygame.draw.rect(self.surf, C_MUTED, (bx, by, bw, bh), 1, border_radius=4)
            self.surf.blit(ms, (bx + 10, by + 5))

        # HUD
        hud.draw(self.surf, self.player, self.floor,
                 FLOOR_NAMES[min(self.floor, len(FLOOR_NAMES) - 1)])

    def _draw_text(self, text, x, y, color, small=False):
        font = pygame.font.SysFont("consolas", 10 if small else 13, bold=True)
        s = font.render(text, True, color)
        self.surf.blit(s, (x, y))
