"""Full-screen combat overlay — turn-based, keyboard-driven."""
import random
import pygame
from sprites import draw_combat_sprite, combat_sprite_size
from data import ITEMS
import sound

# Colors
OVERLAY  = (0, 0, 0, 180)
BG       = (18, 14, 10)
PANEL    = (32, 26, 20)
BORDER   = (80, 65, 48)
TEXT     = (232, 224, 208)
MUTED    = (130, 118, 100)
ACCENT   = (201, 162, 39)
GOOD     = (140, 208, 128)
BAD      = (224, 112, 112)
HP_GOOD  = (90, 161, 82)
HP_LOW   = (184, 74, 58)
BAR_BG   = (50, 42, 34)

LOG_MAX = 9


class CombatScreen:
    def __init__(self, surf, player, enemy):
        self.surf    = surf
        self.player  = player
        self.enemy   = enemy
        self.log     = []
        self.state   = "player_turn"  # player_turn | enemy_turn | won | fled | dead
        self.result  = None
        self.anim_timer = 0           # ms delay before enemy swings

        self._log(f"A {enemy.name} appears!", ACCENT)
        if enemy.is_boss:
            self._log("BOSS BATTLE — no retreat!", BAD)

        self._init_fonts()
        self._build_buttons()

    def _init_fonts(self):
        self.fn  = pygame.font.SysFont("consolas", 14, bold=True)
        self.fsm = pygame.font.SysFont("consolas", 12)
        self.fti = pygame.font.SysFont("consolas", 11)

    def _build_buttons(self):
        self.buttons = [
            {"label": "[A] Attack", "key": pygame.K_a, "action": self.do_attack},
            {"label": "[P] Potion", "key": pygame.K_p, "action": self.do_potion},
        ]
        if not self.enemy.is_boss:
            self.buttons.append({"label": "[R] Run", "key": pygame.K_r, "action": self.do_run})

    def _log(self, text, color=None):
        self.log.append((text, color or TEXT))
        if len(self.log) > LOG_MAX:
            self.log.pop(0)

    # ── actions ──────────────────────────────────────────────────────────

    def do_attack(self):
        if self.state != "player_turn":
            return
        dmg = random.randint(self.player.attack - 1, self.player.attack + 2)
        self.enemy.take_damage(dmg)
        self._log(f"You strike for {dmg} damage.", GOOD)
        if not self.enemy.alive:
            self._victory()
        else:
            self.state = "enemy_turn"
            self.anim_timer = 600  # ms before enemy swings

    def do_potion(self):
        if self.state != "player_turn":
            return
        potions = [i for i in self.player.inventory if ITEMS[i]["kind"] == "potion"]
        if not potions:
            self._log("No potions left.", MUTED)
            return
        pid = potions[0]
        healed = self.player.heal(ITEMS[pid]["power"])
        self.player.remove_item(pid)
        self._log(f"You drink a {ITEMS[pid]['name']}. +{healed} HP.", GOOD)
        self.state = "enemy_turn"
        self.anim_timer = 400

    def do_run(self):
        if self.state != "player_turn" or self.enemy.is_boss:
            return
        if random.random() < 0.55:
            self._log("You slip away!", GOOD)
            self.state = "fled"
            self.result = "fled"
        else:
            self._log("You couldn't escape!", BAD)
            self.state = "enemy_turn"
            self.anim_timer = 400

    def _enemy_attack(self):
        raw = random.randint(self.enemy.atk - 1, self.enemy.atk + 2)
        dmg = self.player.take_damage(raw)
        sound.play("hit")
        self._log(f"{self.enemy.name} hits you for {dmg}.", BAD)
        if not self.player.alive:
            self._log("You have fallen...", BAD)
            self.state = "dead"
            self.result = "dead"
        else:
            self.state = "player_turn"

    def _victory(self):
        self._log(f"{self.enemy.name} defeated!", ACCENT)
        self.player.gold += self.enemy.gold
        leveled = self.player.gain_xp(self.enemy.xp)
        self._log(f"+{self.enemy.xp} XP   +{self.enemy.gold} gold", GOOD)
        if leveled:
            self._log(f"LEVEL UP! Now Lv {self.player.level}!", ACCENT)
            sound.play("levelup")
        self.state = "won"
        self.result = "won"

    # ── update ───────────────────────────────────────────────────────────

    def update(self, dt):
        if self.state == "enemy_turn":
            self.anim_timer -= dt
            if self.anim_timer <= 0:
                self._enemy_attack()

    # ── input ────────────────────────────────────────────────────────────

    def handle(self, event):
        if self.result:
            if event.type == pygame.KEYDOWN and event.key in (
                    pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                return self.result
            return None

        if event.type == pygame.KEYDOWN and self.state == "player_turn":
            for btn in self.buttons:
                if event.key == btn["key"]:
                    btn["action"]()
                    break
        return None

    # ── draw ─────────────────────────────────────────────────────────────

    def draw(self):
        sw, sh = self.surf.get_size()

        # Semi-transparent overlay
        overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.surf.blit(overlay, (0, 0))

        # Main combat panel
        pw, ph = 780, 520
        px_off = (sw - pw) // 2
        py_off = (sh - ph) // 2
        panel_rect = pygame.Rect(px_off, py_off, pw, ph)
        pygame.draw.rect(self.surf, BG, panel_rect, border_radius=8)
        pygame.draw.rect(self.surf, BORDER, panel_rect, 2, border_radius=8)

        # Title
        title = "  !! BOSS BATTLE !!" if self.enemy.is_boss else "Combat"
        t = self.fn.render(title, True, ACCENT)
        self.surf.blit(t, (px_off + pw // 2 - t.get_width() // 2, py_off + 10))

        # Enemy section (left half)
        ex = px_off + 20
        ey = py_off + 40

        # Enemy sprite
        ss = combat_sprite_size(cell=10)
        sprite_surf = pygame.Surface((ss, ss), pygame.SRCALPHA)
        sprite_surf.fill((26, 20, 14))
        draw_combat_sprite(sprite_surf, self.enemy.id, 0, 0, cell=10)
        pygame.draw.rect(sprite_surf, BORDER, (0, 0, ss, ss), 1)
        self.surf.blit(sprite_surf, (ex, ey))

        # Enemy name + HP bar
        en = self.fn.render(self.enemy.name, True,
                            ACCENT if self.enemy.is_boss else TEXT)
        self.surf.blit(en, (ex + ss + 12, ey))
        self._draw_bar(ex + ss + 12, ey + 26, 200, 16,
                       self.enemy.hp, self.enemy.max_hp, HP_LOW,
                       f"HP {self.enemy.hp}/{self.enemy.max_hp}")
        atk_txt = self.fsm.render(f"ATK {self.enemy.atk}   "
                                  f"XP {self.enemy.xp}   Gold {self.enemy.gold}",
                                  True, MUTED)
        self.surf.blit(atk_txt, (ex + ss + 12, ey + 50))

        # Player HP bar (right area)
        prx = px_off + pw // 2 + 20
        pry = py_off + 40
        pl = self.fn.render(f"{self.player.name}  Lv {self.player.level}", True, ACCENT)
        self.surf.blit(pl, (prx, pry))
        hp_col = HP_LOW if self.player.hp / self.player.max_hp < 0.35 else HP_GOOD
        self._draw_bar(prx, pry + 26, 260, 16,
                       self.player.hp, self.player.max_hp, hp_col,
                       f"HP {self.player.hp}/{self.player.max_hp}")
        self._draw_bar(prx, pry + 50, 260, 12,
                       self.player.xp, self.player.xp_next, (74, 137, 194),
                       f"XP {self.player.xp}/{self.player.xp_next}")

        # Divider
        mid_y = py_off + 200
        pygame.draw.line(self.surf, BORDER,
                         (px_off + 12, mid_y), (px_off + pw - 12, mid_y), 1)

        # Combat log
        log_y = mid_y + 8
        for text, color in self.log:
            lt = self.fti.render(text, True, color)
            self.surf.blit(lt, (px_off + 20, log_y))
            log_y += 18

        # Buttons / status
        btn_y = py_off + ph - 52
        pygame.draw.line(self.surf, BORDER,
                         (px_off + 12, btn_y - 6), (px_off + pw - 12, btn_y - 6), 1)

        if self.result:
            msg = {"won": "Victory! Press ENTER to continue.",
                   "fled": "Escaped! Press ENTER to continue.",
                   "dead": "You have fallen. Press ENTER."}.get(self.result, "")
            ms = self.fn.render(msg, True, ACCENT if self.result != "dead" else BAD)
            self.surf.blit(ms, (px_off + pw // 2 - ms.get_width() // 2, btn_y + 8))
        elif self.state == "enemy_turn":
            wt = self.fn.render(f"{self.enemy.name} is attacking...", True, BAD)
            self.surf.blit(wt, (px_off + pw // 2 - wt.get_width() // 2, btn_y + 8))
        else:
            bx = px_off + 20
            for btn in self.buttons:
                bs = self.fn.render(btn["label"], True, ACCENT)
                self.surf.blit(bs, (bx, btn_y + 8))
                bx += bs.get_width() + 40

    def _draw_bar(self, x, y, w, h, cur, mx, color, label=""):
        pygame.draw.rect(self.surf, BAR_BG, (x, y, w, h))
        filled = int(w * max(0, cur) / mx) if mx > 0 else 0
        pygame.draw.rect(self.surf, color, (x, y, filled, h))
        pygame.draw.rect(self.surf, BORDER, (x, y, w, h), 1)
        if label:
            lt = self.fti.render(label, True, TEXT)
            self.surf.blit(lt, (x + w // 2 - lt.get_width() // 2,
                                y + h // 2 - lt.get_height() // 2))
