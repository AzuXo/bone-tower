"""Game content — enemies, items, shop, floor enemy spawns."""

ITEMS = {
    "rusty_sword":   {"name": "Rusty Sword",   "kind": "weapon", "power": 2,  "desc": "A chipped blade."},
    "iron_sword":    {"name": "Iron Sword",    "kind": "weapon", "power": 5,  "desc": "Solid and balanced."},
    "silver_blade":  {"name": "Silver Blade",  "kind": "weapon", "power": 9,  "desc": "Gleams with faint light."},
    "dragon_fang":   {"name": "Dragon Fang",   "kind": "weapon", "power": 14, "desc": "Carved from an ancient beast."},
    "leather_armor": {"name": "Leather Armor", "kind": "armor",  "power": 2,  "desc": "Scuffed but serviceable."},
    "chainmail":     {"name": "Chainmail",     "kind": "armor",  "power": 4,  "desc": "Heavy interlocked rings."},
    "plate_armor":   {"name": "Plate Armor",   "kind": "armor",  "power": 7,  "desc": "Forged steel plates."},
    "small_potion":  {"name": "Small Potion",  "kind": "potion", "power": 15, "desc": "Restores 15 HP."},
    "large_potion":  {"name": "Large Potion",  "kind": "potion", "power": 35, "desc": "Restores 35 HP."},
}

ENEMIES = {
    "giant_rat":   {"name": "Giant Rat",      "hp": 12,  "atk": 3,  "xp": 5,   "gold": 3,   "color": (120, 80,  40)},
    "goblin":      {"name": "Goblin",         "hp": 18,  "atk": 5,  "xp": 8,   "gold": 6,   "color": (60,  140, 60)},
    "skeleton":    {"name": "Skeleton",       "hp": 22,  "atk": 6,  "xp": 10,  "gold": 8,   "color": (220, 210, 180)},
    "orc_warrior": {"name": "Orc Warrior",    "hp": 35,  "atk": 8,  "xp": 18,  "gold": 15,  "color": (50,  100, 50)},
    "dark_mage":   {"name": "Dark Mage",      "hp": 28,  "atk": 11, "xp": 22,  "gold": 20,  "color": (100, 50,  160)},
    "wraith":      {"name": "Wraith",         "hp": 40,  "atk": 12, "xp": 30,  "gold": 25,  "color": (80,  180, 210)},
    "goblin_king": {"name": "Goblin King",    "hp": 55,  "atk": 9,  "xp": 50,  "gold": 40,  "color": (200, 160, 20),  "boss": True},
    "bone_lord":   {"name": "Bone Lord",      "hp": 85,  "atk": 13, "xp": 90,  "gold": 75,  "color": (180, 170, 220), "boss": True},
    "dragon":      {"name": "Ancient Dragon", "hp": 150, "atk": 18, "xp": 250, "gold": 200, "color": (200, 60,  40),  "boss": True},
}

SHOP = {
    "small_potion":  12,
    "large_potion":  30,
    "leather_armor": 25,
    "iron_sword":    40,
    "chainmail":     60,
}

# Enemy spawns per floor: (tile_x, tile_y, enemy_id)
# Bosses should be placed near the stairs/exit.
FLOOR_ENEMIES = [
    # Floor 0 — The Damp Cellar
    [
        (7,  4,  "giant_rat"),
        (22, 4,  "giant_rat"),
        (13, 11, "goblin"),
        (30, 11, "goblin"),
        (10, 20, "goblin"),
        (26, 20, "goblin"),
        (35, 14, "goblin_king"),   # boss
    ],
    # Floor 1 — The Bone Halls
    [
        (6,  4,  "skeleton"),
        (20, 4,  "skeleton"),
        (33, 4,  "skeleton"),
        (10, 12, "dark_mage"),
        (27, 12, "skeleton"),
        (15, 20, "skeleton"),
        (32, 20, "dark_mage"),
        (35, 14, "bone_lord"),     # boss
    ],
    # Floor 2 — The Dragon's Roost
    [
        (6,  4,  "orc_warrior"),
        (22, 4,  "wraith"),
        (35, 4,  "orc_warrior"),
        (12, 12, "wraith"),
        (28, 12, "orc_warrior"),
        (8,  20, "wraith"),
        (30, 20, "orc_warrior"),
        (35, 14, "dragon"),        # final boss
    ],
]

# Chest loot per floor (one chest per floor)
FLOOR_CHESTS = [
    "rusty_sword",
    "chainmail",
    "silver_blade",
]
