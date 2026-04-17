"""Top-down overworld: tile rendering, player movement, encounter logic."""
import random
import math
import pygame
from maps import (FLOOR_GRIDS, MAP_W, MAP_H, NUM_FLOORS,
                  TILE_FLOOR, TILE_WALL, TILE_GRASS,
                  TILE_STAIRS_DOWN, TILE_STAIRS_UP,
                  TILE_CHEST, TILE_SHOP, TILE_REST,
                  TILE_TORCH, TILE_CRACK, TILE_PILLAR,
                  player_start, is_walkable, tile_at)
from data import FLOOR_ENEMIES, FLOOR_CHESTS, ITEMS
from entities import Enemy
from sprites import draw_overworld_enemy
import hud

TILE   = 32       # tile size in pixels
HUD_H  = hud.HUD_H

FLOOR_NAMES = ["The Damp Cellar", "The Bone Halls", "The Dragon's Roost"]

# Tile base colors
C_WALL   = (40,  33,  26)
C_FLOOR  = (62,  52,  42)
C_GRASS  = (45,  72,  38)
C_STAIR  = (201, 162, 39)
C_CHEST  = (180, 140, 50)
C_SHOP   = (80,  130, 180)
C_REST   = (160, 90,  200)
C_CRACK  = (52,  43,  34)   # slightly lighter floor variant
C_PILLAR = (55,  48,  40)   # stone pillar base
C_BORDER = (30,  24,  18)
C_PLAYER = (220, 210, 180)
C_ACCENT = (201, 162, 39)
C_MSG    = (232, 224, 208)
C_MUTED  = (120, 108, 90)

GRASS_ENCOUNTER_CHANCE = 0.20
MOVE_DELAY = 140   # ms between player steps


class MapEnemy:
    def __init__(self, tx, ty, enemy_id):
        self.tx       = tx
        self.ty       = ty
        self.enemy_id = enemy_id
        self.defeated = False
        # Patrol state
        self.home_tx         = tx
        self.home_ty         = ty
        self.patrol_radius   = 3
        self.patrol_timer    = random.uniform(0, 2500)
        self.patrol_interval = random.uniform(1800, 3200)


class WorldScreen:
    def __init__(self, surf, player, floor=0, px=None, py=None,
                 defeated=None):
        self.surf   = surf
        self.player = player
        self.floor  = floor

        sx, sy = player_start(floor)
        self.px = px if px is not None else sx
        self.py = py if py is not None else sy

        self.vw = surf.get_width()
        self.vh = surf.get_height() - HUD_H

        self.cam_x = 0
        self.cam_y = 0

        self._load_floor(floor, defeated)

        self.move_timer  = 0
        self.message     = ""
        self.msg_timer   = 0
        self.chest_taken = [False] * NUM_FLOORS
        self.shop_open   = False
        self.shop_items  = []

        # Animated player state
        self.facing     = "down"   # "up" | "down" | "left" | "right"
        self.walk_frame = 0        # 0 or 1, toggled on each step
        self.step_bob   = 0.0      # decays to 0 between steps

        if defeated:
            for fi, floor_list in enumerate(defeated):
                for ei, is_defeated in enumerate(floor_list):
                    if is_defeated and fi < len(self._all_enemies):
                        self._all_enemies[fi][ei].defeated = True

    def _load_floor(self, floor_idx, defeated=None):
        self.floor = floor_idx
        self._all_enemies = []
        for fi in range(NUM_FLOORS):
            self._all_enemies.append(
                [MapEnemy(tx, ty, eid) for tx, ty, eid in FLOOR_ENEMIES[fi]])
        self.enemies = self._all_enemies[floor_idx]

    def _current_enemies(self):
        return self._all_enemies[self.floor]

    def defeated_state(self):
        return [[e.defeated for e in fl] for fl in self._all_enemies]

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

    # ── update ───────────────────────────────────────────────────────────

    def update(self, dt, keys):
        self.move_timer = max(0, self.move_timer - dt)
        if self.msg_timer > 0:
            self.msg_timer -= dt

        # Decay step bob
        if self.step_bob > 0:
            self.step_bob = max(0.0, self.step_bob - dt / 80.0)

        result = self._update_player(dt, keys)
        self._update_patrols(dt)
        return result

    def _update_player(self, dt, keys):
        if self.move_timer > 0:
            return None

        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx =  1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy = -1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy =  1

        if dx == 0 and dy == 0:
            return None

        if dx > 0:   self.facing = "right"
        elif dx < 0: self.facing = "left"
        elif dy > 0: self.facing = "down"
        else:        self.facing = "up"

        nx, ny = self.px + dx, self.py + dy

        for e in self._current_enemies():
            if not e.defeated and e.tx == nx and e.ty == ny:
                self.move_timer = MOVE_DELAY
                return ("combat", e)

        if not is_walkable(self.floor, nx, ny):
            return None

        self.px, self.py = nx, ny
        self.move_timer  = MOVE_DELAY
        self.walk_frame  = 1 - self.walk_frame
        self.step_bob    = 1.0
        self._center_camera()

        return self._handle_tile(nx, ny)

    def _update_patrols(self, dt):
        """Move each live enemy randomly within its patrol radius."""
        current  = self._current_enemies()
        occupied = {(e.tx, e.ty) for e in current if not e.defeated}

        for e in current:
            if e.defeated:
                continue
            e.patrol_timer -= dt
            if e.patrol_timer > 0:
                continue
            e.patrol_timer = e.patrol_interval

            dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
            random.shuffle(dirs)
            for ddx, ddy in dirs:
                nx, ny = e.tx + ddx, e.ty + ddy
                if abs(nx - e.home_tx) > e.patrol_radius:
                    continue
                if abs(ny - e.home_ty) > e.patrol_radius:
                    continue
                if not is_walkable(self.floor, nx, ny):
                    continue
                t = tile_at(self.floor, nx, ny)
                if t in (TILE_CHEST, TILE_SHOP, TILE_REST,
                         TILE_STAIRS_DOWN, TILE_STAIRS_UP):
                    continue
                if (nx, ny) in occupied:
                    continue
                if nx == self.px and ny == self.py:
                    continue
                occupied.discard((e.tx, e.ty))
                e.tx, e.ty = nx, ny
                occupied.add((nx, ny))
                break

    def _handle_tile(self, tx, ty):
        t = tile_at(self.floor, tx, ty)

        if t == TILE_GRASS:
            if random.random() < GRASS_ENCOUNTER_CHANCE:
                pool = [(x, y, eid) for (x, y, eid) in FLOOR_ENEMIES[self.floor]
                        if eid not in ("bone_lord", "dragon", "goblin_king")]
                if pool:
                    _, _, eid = random.choice(pool)
                    temp = MapEnemy(tx, ty, eid)
                    temp.defeated = True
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
                return ("pickup",)

        elif t == TILE_SHOP:
            return ("shop",)

        elif t == TILE_REST:
            healed = self.player.heal(self.player.max_hp)
            if healed:
                self._show_msg(f"You rest at the shrine. +{healed} HP.")
                return ("rest",)
            else:
                self._show_msg("You are already at full health.")

        return None

    def enemy_defeated(self, map_enemy):
        map_enemy.defeated = True

    def go_to_floor(self, new_floor, from_stairs):
        self.floor = new_floor
        sx, sy = player_start(new_floor)
        if from_stairs == "up":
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
        now = pygame.time.get_ticks()

        TCOL = {
            TILE_FLOOR:       C_FLOOR,
            TILE_WALL:        C_WALL,
            TILE_GRASS:       C_GRASS,
            TILE_STAIRS_DOWN: C_STAIR,
            TILE_STAIRS_UP:   C_STAIR,
            TILE_CHEST:       C_CHEST,
            TILE_SHOP:        C_SHOP,
            TILE_REST:        C_REST,
            TILE_CRACK:       C_CRACK,
            TILE_PILLAR:      C_PILLAR,
            TILE_TORCH:       C_FLOOR,   # torch sits on floor tile
        }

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
                if t != TILE_WALL:
                    pygame.draw.rect(self.surf, C_BORDER,
                                     (sx, sy, TILE, TILE), 1)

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
                elif t == TILE_TORCH:
                    self._draw_torch(sx, sy, tx, ty, now)
                elif t == TILE_CRACK:
                    self._draw_crack(sx, sy)
                elif t == TILE_PILLAR:
                    self._draw_pillar(sx, sy)

        # Enemies
        for e in self._current_enemies():
            if e.defeated:
                continue
            esx = e.tx * TILE - self.cam_x + 2
            esy = e.ty * TILE - self.cam_y + 2
            if -TILE < esx < self.vw and -TILE < esy < self.vh:
                draw_overworld_enemy(self.surf, e.enemy_id, esx, esy, size=28)

        self._draw_player()

        if self.msg_timer > 0:
            font = pygame.font.SysFont("consolas", 14, bold=True)
            ms = font.render(self.message, True, C_MSG)
            bw, bh = ms.get_width() + 20, ms.get_height() + 10
            bx = self.surf.get_width() // 2 - bw // 2
            by = self.vh - 60
            pygame.draw.rect(self.surf, (20, 16, 12), (bx, by, bw, bh),
                             border_radius=4)
            pygame.draw.rect(self.surf, C_MUTED, (bx, by, bw, bh), 1,
                             border_radius=4)
            self.surf.blit(ms, (bx + 10, by + 5))

        hud.draw(self.surf, self.player, self.floor,
                 FLOOR_NAMES[min(self.floor, len(FLOOR_NAMES) - 1)])

    # ── tile decorations ──────────────────────────────────────────────────

    def _draw_torch(self, sx, sy, tx, ty, now):
        """Animated flickering torch: wall bracket + flame."""
        phase  = math.sin(now * 0.006 + tx * 1.3 + ty * 0.7)
        phase2 = math.sin(now * 0.009 + tx * 0.5 - ty * 1.1)

        # Wall bracket
        pygame.draw.rect(self.surf, (80, 65, 50), (sx + 13, sy + 18, 6, 8))
        pygame.draw.rect(self.surf, (55, 45, 35), (sx + 14, sy + 17, 4, 3))

        # Outer flame (orange)
        fr = int(min(255, 220 + phase  * 20))
        fg = int(max(0,    90 + phase  * 30))
        flame_col = (fr, fg, 0)
        # Inner glow (yellow-white)
        glow_col  = (255, int(min(255, 200 + phase2 * 40)), 20)

        h = int(9 + phase * 2)
        w = int(6 + phase2 * 1)
        pygame.draw.ellipse(self.surf, flame_col,
                            (sx + 11, sy + 8,  w + 3, h))
        pygame.draw.ellipse(self.surf, glow_col,
                            (sx + 13, sy + 10, w,     h - 3))

        # Soft ambient glow (blended circle)
        glow = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        alpha = int(28 + phase * 8)
        pygame.draw.circle(glow, (255, 150, 0, max(0, alpha)),
                           (TILE // 2, TILE // 2), TILE // 2)
        self.surf.blit(glow, (sx, sy))

    def _draw_crack(self, sx, sy):
        """Subtle crack lines on a floor tile."""
        c = (44, 36, 28)
        pygame.draw.line(self.surf, c, (sx + 6,  sy + 10), (sx + 18, sy + 22), 1)
        pygame.draw.line(self.surf, c, (sx + 18, sy + 10), (sx + 10, sy + 18), 1)
        pygame.draw.line(self.surf, c, (sx + 10, sy + 18), (sx + 14, sy + 26), 1)

    def _draw_pillar(self, sx, sy):
        """Stone pillar with highlight/shadow edges."""
        base  = (70, 60, 50)
        mid   = (90, 78, 64)
        light = (110, 96, 80)
        dark  = (45, 38, 30)
        pygame.draw.rect(self.surf, base,  (sx + 4,  sy + 4,  24, 24))
        pygame.draw.rect(self.surf, light, (sx + 4,  sy + 4,  3,  24))
        pygame.draw.rect(self.surf, light, (sx + 4,  sy + 4,  24,  3))
        pygame.draw.rect(self.surf, dark,  (sx + 25, sy + 4,  3,  24))
        pygame.draw.rect(self.surf, dark,  (sx + 4,  sy + 25, 24,  3))
        pygame.draw.rect(self.surf, mid,   (sx + 8,  sy + 8,  16, 16))
        pygame.draw.rect(self.surf, dark,  (sx + 4,  sy + 8,  24,  2))

    # ── animated player ───────────────────────────────────────────────────

    def _draw_player(self):
        px_s = self.px * TILE - self.cam_x
        py_s = self.py * TILE - self.cam_y

        # Vertical bob on each step
        bob = int(self.step_bob * 2) if self.walk_frame == 1 else 0

        SKIN  = C_PLAYER
        COAT  = (140, 100, 65)
        PANTS = (80,  65,  50)
        BOOT  = (55,  42,  30)
        EYE   = (40,  32,  24)
        HAIR  = (80,  60,  40)

        by = py_s - bob   # base y with bob applied

        # Shadow (always on ground)
        pygame.draw.ellipse(self.surf, (20, 16, 12),
                            (px_s + 7, py_s + 26, 18, 6))

        # ── legs ─────────────────────────────────────────────────────
        if self.facing in ("down", "up"):
            lx = (px_s + 8,  by + 20) if self.walk_frame == 0 else (px_s + 8,  by + 22)
            rx = (px_s + 17, by + 22) if self.walk_frame == 0 else (px_s + 17, by + 20)
            pygame.draw.rect(self.surf, PANTS, (*lx, 6, 7))
            pygame.draw.rect(self.surf, PANTS, (*rx, 6, 7))
            pygame.draw.rect(self.surf, BOOT,  (px_s + 7,  by + 26, 7, 3))
            pygame.draw.rect(self.surf, BOOT,  (px_s + 16, by + 26, 7, 3))
        else:
            stride = 3 if self.walk_frame == 0 else -1
            pygame.draw.rect(self.surf, PANTS, (px_s + 10, by + 20 + stride, 5, 6))
            pygame.draw.rect(self.surf, PANTS, (px_s + 16, by + 20 - stride, 5, 6))
            pygame.draw.rect(self.surf, BOOT,  (px_s + 9,  by + 25, 14, 3))

        # ── body ─────────────────────────────────────────────────────
        pygame.draw.rect(self.surf, COAT,
                         (px_s + 8, by + 11, 16, 10), border_radius=2)

        # ── arms ─────────────────────────────────────────────────────
        swing = 2 if self.walk_frame == 0 else -2
        if self.facing == "left":
            pygame.draw.rect(self.surf, SKIN, (px_s + 18, by + 12 + swing, 5, 8))
        elif self.facing == "right":
            pygame.draw.rect(self.surf, SKIN, (px_s + 9,  by + 12 - swing, 5, 8))
        else:
            pygame.draw.rect(self.surf, SKIN, (px_s + 4,  by + 12 - swing, 4, 8))
            pygame.draw.rect(self.surf, SKIN, (px_s + 24, by + 12 + swing, 4, 8))

        # ── head ─────────────────────────────────────────────────────
        pygame.draw.circle(self.surf, SKIN, (px_s + 16, by + 8), 7)

        # ── eyes ─────────────────────────────────────────────────────
        if self.facing == "down":
            pygame.draw.circle(self.surf, EYE, (px_s + 13, by + 9), 2)
            pygame.draw.circle(self.surf, EYE, (px_s + 19, by + 9), 2)
        elif self.facing == "up":
            pygame.draw.line(self.surf, HAIR,
                             (px_s + 12, by + 2), (px_s + 20, by + 2), 2)
        elif self.facing == "right":
            pygame.draw.circle(self.surf, EYE, (px_s + 19, by + 8), 2)
        elif self.facing == "left":
            pygame.draw.circle(self.surf, EYE, (px_s + 13, by + 8), 2)

        # ── hair tuft ────────────────────────────────────────────────
        pygame.draw.arc(self.surf, HAIR,
                        (px_s + 10, by + 1, 12, 8),
                        math.pi * 0.1, math.pi * 0.9, 3)

    def _draw_text(self, text, x, y, color, small=False):
        font = pygame.font.SysFont("consolas", 10 if small else 13, bold=True)
        s = font.render(text, True, color)
        self.surf.blit(s, (x, y))
