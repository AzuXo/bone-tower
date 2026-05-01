"""Player state, leveling, inventory, and skill tree."""
from data import ITEMS


class Player:
    def __init__(self, name):
        self.name       = name
        self.level      = 1
        self.xp         = 0
        self.xp_next    = 20
        self.max_hp     = 40
        self.hp         = 40
        self.base_atk   = 4
        self.base_def   = 0
        self.gold       = 10
        self.inventory  = ["small_potion", "small_potion", "small_potion"]
        self.weapon     = None
        self.armor      = None
        self.skill_points = 0
        # status_effects: {"poison": {"turns": N, "dmg": D}, "stun": {"turns": 1}, ...}
        self.status_effects = {}

    @property
    def attack(self):
        return self.base_atk + (ITEMS[self.weapon]["power"] if self.weapon else 0)

    @property
    def defense(self):
        return self.base_def + (ITEMS[self.armor]["power"] if self.armor else 0)

    def heal(self, amount):
        before   = self.hp
        self.hp  = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def take_damage(self, raw):
        dmg     = max(1, raw - self.defense)
        self.hp = max(0, self.hp - dmg)
        return dmg

    @property
    def alive(self):
        return self.hp > 0

    def gain_xp(self, amount):
        """Award XP. Returns number of levels gained (0 if none).
        Each level grants base stats (+4 HP, +1 ATK) plus one skill point
        for the player to spend in the skill tree.
        """
        self.xp    += amount
        leveled     = 0
        while self.xp >= self.xp_next:
            self.xp      -= self.xp_next
            self.level   += 1
            self.xp_next  = int(self.xp_next * 1.6)
            # Base growth (smaller than before; skill tree provides the rest)
            self.max_hp  += 4
            self.base_atk += 1
            self.hp       = self.max_hp
            self.skill_points += 1
            leveled += 1
        return leveled

    def apply_status(self, effect):
        """Apply a status effect. Refreshes existing effects."""
        if effect == "poison":
            self.status_effects["poison"] = {"turns": 3, "dmg": 3}
        elif effect == "burn":
            self.status_effects["burn"]   = {"turns": 3, "dmg": 4}
        elif effect == "stun":
            self.status_effects["stun"]   = {"turns": 1}

    def tick_status(self):
        """Tick damage-over-time effects. Returns list of (effect, dmg_dealt)."""
        results   = []
        to_remove = []
        for eff, data in self.status_effects.items():
            if eff in ("poison", "burn"):
                dmg     = data["dmg"]
                self.hp = max(0, self.hp - dmg)
                results.append((eff, dmg))
            data["turns"] -= 1
            if data["turns"] <= 0:
                to_remove.append(eff)
        for eff in to_remove:
            del self.status_effects[eff]
        return results

    def is_stunned(self):
        return "stun" in self.status_effects

    def add_item(self, item_id):
        self.inventory.append(item_id)

    def remove_item(self, item_id):
        self.inventory.remove(item_id)

    def equip(self, item_id):
        kind = ITEMS[item_id]["kind"]
        if kind == "weapon":
            if self.weapon:
                self.inventory.append(self.weapon)
            self.weapon = item_id
        elif kind == "armor":
            if self.armor:
                self.inventory.append(self.armor)
            self.armor = item_id
        else:
            return False
        self.inventory.remove(item_id)
        return True

    def to_dict(self):
        return {
            "name": self.name, "level": self.level, "xp": self.xp,
            "xp_next": self.xp_next, "max_hp": self.max_hp, "hp": self.hp,
            "base_atk": self.base_atk, "base_def": self.base_def,
            "gold": self.gold, "inventory": self.inventory,
            "weapon": self.weapon, "armor": self.armor,
            "skill_points": self.skill_points,
        }

    @classmethod
    def from_dict(cls, d):
        p             = cls.__new__(cls)
        p.name        = d["name"];    p.level    = d["level"];    p.xp       = d["xp"]
        p.xp_next     = d["xp_next"]; p.max_hp   = d["max_hp"];   p.hp       = d["hp"]
        p.base_atk    = d["base_atk"]; p.base_def = d["base_def"]
        p.gold        = d["gold"];     p.inventory = d["inventory"]
        p.weapon      = d["weapon"];   p.armor    = d["armor"]
        p.skill_points    = d.get("skill_points", 0)
        p.status_effects  = {}   # never persisted; always starts clean
        return p
