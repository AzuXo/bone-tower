"""Bottom HUD strip: player stats, HP/XP bars, floor label, controls."""
import pygame
from data import ITEMS

# Colors
BG      = (22, 18, 14)
PANEL   = (35, 29, 22)
TEXT    = (232, 224, 208)
MUTED   = (130, 118, 100)
ACCENT  = (201, 162, 39)
HP_GOOD = (90, 161, 82)
HP_LOW  = (184, 74, 58)
XP_COL  = (74, 137, 194)
BAR_BG  = (50, 42, 34)

HUD_H = 80


def _bar(surf, x, y, w, h, cur, mx, fill_color, label=""):
    pygame.draw.rect(surf, BAR_BG,   (x, y, w, h))
    filled = int(w * max(0, cur) / mx) if mx > 0 else 0
    pygame.draw.rect(surf, fill_color, (x, y, filled, h))
    pygame.draw.rect(surf, MUTED,    (x, y, w, h), 1)
    if label:
        font = pygame.font.SysFont("consolas", 11)
        txt = font.render(label, True, TEXT)
        surf.blit(txt, (x + w // 2 - txt.get_width() // 2,
                        y + h // 2 - txt.get_height() // 2))


def draw(surf, player, floor_num, floor_name):
    sw = surf.get_width()
    top = surf.get_height() - HUD_H

    pygame.draw.rect(surf, PANEL, (0, top, sw, HUD_H))
    pygame.draw.line(surf, MUTED, (0, top), (sw, top), 1)

    fn  = pygame.font.SysFont("consolas", 13, bold=True)
    fsm = pygame.font.SysFont("consolas", 11)

    # Left: name + level + gold
    name_surf = fn.render(f"{player.name}  Lv {player.level}", True, ACCENT)
    surf.blit(name_surf, (12, top + 8))

    stats = fsm.render(
        f"ATK {player.attack}  DEF {player.defense}  Gold {player.gold}", True, TEXT)
    surf.blit(stats, (12, top + 28))

    weapon = ITEMS[player.weapon]["name"] if player.weapon else "fists"
    armor  = ITEMS[player.armor]["name"]  if player.armor  else "none"
    gear = fsm.render(f"{weapon} / {armor}", True, MUTED)
    surf.blit(gear, (12, top + 46))

    # Center: HP bar + XP bar
    cx = sw // 2 - 120
    hp_label = f"HP {player.hp}/{player.max_hp}"
    hp_col = HP_LOW if player.hp / player.max_hp < 0.35 else HP_GOOD
    _bar(surf, cx, top + 12, 240, 16, player.hp, player.max_hp, hp_col, hp_label)
    xp_label = f"XP {player.xp}/{player.xp_next}"
    _bar(surf, cx, top + 36, 240, 14, player.xp, player.xp_next, XP_COL, xp_label)

    # Right: floor label + controls
    fl = fn.render(f"Floor {floor_num + 1}: {floor_name}", True, ACCENT)
    surf.blit(fl, (sw - fl.get_width() - 12, top + 8))
    hint = fsm.render("Arrows/WASD: move   I: inventory   Esc: quit", True, MUTED)
    surf.blit(hint, (sw - hint.get_width() - 12, top + 30))
