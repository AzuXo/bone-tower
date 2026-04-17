"""Tile maps for each floor.

Tile chars:
  '#' = wall       '.' = floor      'g' = grass (random encounter)
  '>' = stairs down  '<' = stairs up
  'C' = chest      'S' = shop       'R' = rest shrine
  'P' = player start (becomes floor tile)
  'T' = torch (walkable, animated flame drawn on tile)
  'X' = cracked floor (walkable, decorative)
  'O' = pillar (non-walkable obstacle)

Maps are auto-padded/trimmed to MAP_W x MAP_H.
"""

TILE_FLOOR       = 0
TILE_WALL        = 1
TILE_GRASS       = 2
TILE_STAIRS_DOWN = 3
TILE_STAIRS_UP   = 4
TILE_CHEST       = 5
TILE_SHOP        = 6
TILE_REST        = 7
TILE_TORCH       = 8   # walkable, decorative flame
TILE_CRACK       = 9   # walkable, cracked floor variant
TILE_PILLAR      = 10  # non-walkable stone pillar

MAP_W = 40
MAP_H = 28

CHAR_MAP = {
    '#': TILE_WALL,  '.': TILE_FLOOR, 'g': TILE_GRASS,
    '>': TILE_STAIRS_DOWN, '<': TILE_STAIRS_UP,
    'C': TILE_CHEST, 'S': TILE_SHOP,  'R': TILE_REST,
    'T': TILE_TORCH, 'X': TILE_CRACK, 'O': TILE_PILLAR,
    'P': TILE_FLOOR,   # special: marks player start, stored separately
}

# Raw string maps — rows auto-padded with '#' to MAP_W, count auto-filled to MAP_H
_FLOOR_STRINGS = [

    # ── Floor 0: The Damp Cellar ─────────────────────────────────────────
    # Chest room NW, rest shrine mid-left, shop bottom-center.
    # Torches (T) near rooms; cracks (X) on old stone; pillars (O) in open areas.
    """
########################################
#P.....................................#
#...............X......................#
#.gg..gg...............................#
#.gg..gg...........O...................#
#........................X.............#
#..T..#####............................#
#.....#...#............................#
#.....#.C.#............................#
#.....#####............................#
#....................X.........O.......#
#.....gg....gg.........................#
#.....gg....gg.........................#
#................................X.....#
#..T.......#####.......................#
#..........#...#.......................#
#..........#.R.#.......................#
#..........#####.......................#
#...................................O..#
#.................gg..gg...............#
#.................gg..gg...............#
#...............X......................#
#.....................#######...........#
#.....................#.S...#...........#
#.....................#######...........#
#....................T.................#
#.....................................>#
########################################
""",

    # ── Floor 1: The Bone Halls ──────────────────────────────────────────
    # Paired chest/rest rooms; shop bottom-left (fixed width).
    # Bones and decay: pillars in lower hall, cracks throughout.
    """
########################################
#<.....................................#
#...................X..................#
#......................................#
#.gg.gg.................gg.gg..........#
#.gg.gg.................gg.gg..........#
#.T....................................#
#...########.......########............#
#...#......#.......#......#............#
#...#..C...#.......#..R...#............#
#...#......#.......#......#............#
#...########.......########............#
#......................................#
#....gg.gg...................gg.gg......#
#....gg.gg...................gg.gg......#
#..########............................#
#..#......#............................#
#..#..S...#............................#
#..########............................#
#..................................T...#
#.gg.gg.................gg.gg..........#
#.gg.gg.................gg.gg..........#
#...X..................................#
#.....O................O...............#
#......................................#
#......................................#
#.....................................>#
########################################
""",

    # ── Floor 2: The Dragon's Roost ──────────────────────────────────────
    # High volcanic tower. Cracks and pillars are frequent.
    # Dragon guards the final stairs.
    """
########################################
#<.....................................#
#......................................#
#..............X.......................#
#.gg..gg...............gg..gg..........#
#.gg..gg...............gg..gg..........#
#.............................T........#
#....########......########............#
#....#......#......#......#............#
#....#..C...#......#..R...#............#
#....#......#......#......#............#
#....########......########............#
#......................................#
#..gg..gg...............gg..gg.........#
#..gg..gg...............gg..gg.........#
#......................................#
#.....######.......######..............#
#.....#....#.......#....#..............#
#.....#.S..#.......#....#..............#
#.....######.......######..............#
#......................................#
#.gg..gg...............gg..gg..........#
#.gg..gg..X............gg..gg..X......#
#.O....................O...............#
#......................................#
#......................................#
#.....................................>#
########################################
""",
]


def _parse(raw):
    lines = [l for l in raw.split('\n') if l.strip()]
    grid = []
    starts = {}   # special positions keyed by char

    for y, line in enumerate(lines[:MAP_H]):
        row = []
        for x, ch in enumerate(list(line.ljust(MAP_W, '#'))[:MAP_W]):
            if ch == 'P':
                starts['player'] = (x, y)
            tile = CHAR_MAP.get(ch, TILE_WALL)
            row.append(tile)
        grid.append(row)

    # Pad rows if map is shorter than MAP_H
    while len(grid) < MAP_H:
        grid.append([TILE_WALL] * MAP_W)

    return grid, starts


# Pre-parsed floor data
_parsed = [_parse(s) for s in _FLOOR_STRINGS]
FLOOR_GRIDS  = [p[0] for p in _parsed]
FLOOR_STARTS = [p[1] for p in _parsed]

NUM_FLOORS = len(FLOOR_GRIDS)


def player_start(floor):
    """Return (x, y) tile coords for the player start on a floor."""
    return FLOOR_STARTS[floor].get('player', (2, 2))


def is_walkable(floor, tx, ty):
    if tx < 0 or ty < 0 or tx >= MAP_W or ty >= MAP_H:
        return False
    t = FLOOR_GRIDS[floor][ty][tx]
    return t not in (TILE_WALL, TILE_PILLAR)


def tile_at(floor, tx, ty):
    if tx < 0 or ty < 0 or tx >= MAP_W or ty >= MAP_H:
        return TILE_WALL
    return FLOOR_GRIDS[floor][ty][tx]
