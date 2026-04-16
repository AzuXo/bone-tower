"""Pixel-art combat sprites rendered onto pygame Surfaces.

Each sprite is a 12x12 grid of palette characters. '.' = transparent.
draw_combat_sprite() returns a scaled Surface for the combat screen.
draw_overworld_enemy() draws a 30x30 colored icon onto the world surface.
"""
import pygame

PALETTE = {
    ".": None,
    "K": (20,  20,  20),
    "w": (242, 237, 224),
    "r": (192, 57,  43),
    "R": (110, 30,  23),
    "g": (94,  161, 71),
    "G": (47,  91,  40),
    "y": (228, 195, 64),
    "b": (232, 223, 194),
    "B": (156, 144, 120),
    "o": (213, 117, 48),
    "p": (122, 75,  178),
    "P": (61,  36,  97),
    "n": (107, 74,  43),
    "N": (63,  42,  21),
    "s": (154, 154, 154),
    "S": (74,  74,  74),
    "c": (126, 196, 216),
    "C": (53,  95,  112),
    "d": (138, 58,  47),
    "D": (74,  30,  23),
}

SPRITES = {
    "giant_rat": [
        "............",
        "............",
        "..N......N..",
        ".NnN....NnN.",
        ".nnn....nnn.",
        "nnnnnnnnnnnn",
        "nnwKnnnnKwnn",
        "nnnnnKKnnnnn",
        "nnnnnnnnnnnn",
        ".nn.nn.nn.nn",
        "..K..K..K..K",
        "............",
    ],
    "goblin": [
        "............",
        "...gggggg...",
        "..gggggggg..",
        ".ggKggggKgg.",
        ".gggggggggg.",
        "..ggwKKwgg..",
        "...gggggg...",
        "..g.gggg.g..",
        ".gg.gggg.gg.",
        ".g...gg...g.",
        "....g..g....",
        "....K..K....",
    ],
    "skeleton": [
        "............",
        "...bbbbbb...",
        "..bbbbbbbb..",
        ".bbKKbbKKbb.",
        ".bbKKbbKKbb.",
        ".bbbbbbbbbb.",
        "..bbbKKbbb..",
        "..bKbKKbKb..",
        "...bbbbbb...",
        ".b.b.bb.b.b.",
        ".b.b.bb.b.b.",
        "............",
    ],
    "orc_warrior": [
        "............",
        "...GGGGGG...",
        "..GggggggG..",
        ".GgKggggKgG.",
        ".GgggggggG..",
        ".GgwggggwgG.",
        "..GggKKggG..",
        "..GGggggGG..",
        ".GGGGGGGGGG.",
        "GGGnnnnnnGGG",
        ".G.nnnnnn.G.",
        ".K.K....K.K.",
    ],
    "dark_mage": [
        "............",
        "....PPPP....",
        "...PPPPPP...",
        "..PPppppPP..",
        ".PpppppppP..",
        ".PprrpppPP..",
        ".PpppppppP..",
        "..PPppppPP..",
        "...PPpyPP...",
        "....PPPP....",
        "...PP..PP...",
        "..PP....PP..",
    ],
    "wraith": [
        "............",
        "....cccc....",
        "...cCCCCc...",
        "..cCCCCCCc..",
        "..cCKCCKCc..",
        "..cCCCCCCc..",
        "..cCCCCCCc..",
        "..cCCCCCCc..",
        ".cCCCCCCCCc.",
        ".c.CCCCCC.c.",
        "..c..CC..c..",
        "...c....c...",
    ],
    "goblin_king": [
        "....yyyy....",
        "...yKyKyK...",
        "...gggggg...",
        "..gggggggg..",
        ".gKgggggKg..",
        ".gggggggggg.",
        ".ggwKKKKwgg.",
        "..ggggggggg.",
        ".GGGGGGGGGG.",
        "GGnnnnnnnnGG",
        "GGnnnnnnnnGG",
        "..K......K..",
    ],
    "bone_lord": [
        "....KKKK....",
        "...KKbbKK...",
        "..bbbbbbbb..",
        ".bbrrbbrrbb.",
        ".bbrrbbrrbb.",
        ".bbbbbbbbbb.",
        "..bbKbbKbb..",
        "..bbKKKKbb..",
        "..bKbbbbKb..",
        ".PPPPbbPPPP.",
        "PPPPPbbPPPPP",
        "P.P.P..P.P.P",
    ],
    "dragon": [
        "...ddd...d..",
        "..dddddddd..",
        ".ddDDddddDd.",
        "ddyKddddKydd",
        "ddddwwwwdddd",
        ".dwwKKKKww..",
        "..ooooooo...",
        ".ddddddddd..",
        "dDDdddddDDd.",
        "dDDdddddDDd.",
        ".d.ddddd.d..",
        "..K..d..K...",
    ],
}


def draw_combat_sprite(surface, enemy_id, x, y, cell=10):
    """Draw a scaled-up pixel sprite at (x,y) on surface."""
    sprite = SPRITES.get(enemy_id)
    if not sprite:
        return
    pad = 4
    for row_i, row in enumerate(sprite):
        for col_i, ch in enumerate(row[:12]):
            color = PALETTE.get(ch)
            if not color:
                continue
            rect = pygame.Rect(x + pad + col_i * cell,
                               y + pad + row_i * cell,
                               cell, cell)
            pygame.draw.rect(surface, color, rect)


def combat_sprite_size(cell=10):
    return 12 * cell + 8   # 128 px at cell=10


def draw_overworld_enemy(surface, enemy_id, x, y, size=28):
    """Draw a compact colored enemy icon centered at tile pixel (x,y)."""
    from data import ENEMIES
    spec = ENEMIES.get(enemy_id, {})
    color = spec.get("color", (160, 80, 80))
    is_boss = spec.get("boss", False)

    cx, cy = x + size // 2, y + size // 2
    half = size // 2

    # Outline
    outline = tuple(max(0, c - 60) for c in color)
    pygame.draw.rect(surface, outline, (x, y, size, size), border_radius=4)
    pygame.draw.rect(surface, color,   (x + 2, y + 2, size - 4, size - 4), border_radius=3)

    # Boss gets a gold crown indicator on top
    if is_boss:
        crown = (228, 195, 64)
        pts = [(cx - 8, y + 2), (cx - 4, y - 4), (cx, y + 2),
               (cx + 4, y - 4), (cx + 8, y + 2)]
        pygame.draw.polygon(surface, crown, pts)

    # Simple eyes
    eye_color = (255, 255, 255)
    pygame.draw.circle(surface, eye_color, (cx - 5, cy - 2), 3)
    pygame.draw.circle(surface, eye_color, (cx + 5, cy - 2), 3)
    pygame.draw.circle(surface, (20, 20, 20), (cx - 5, cy - 2), 1)
    pygame.draw.circle(surface, (20, 20, 20), (cx + 5, cy - 2), 1)
