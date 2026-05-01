"""Enemy entity built from data."""
import random
from data import ENEMIES, ENEMY_MOVES


class Enemy:
    def __init__(self, enemy_id):
        spec = ENEMIES[enemy_id]
        self.id       = enemy_id
        self.name     = spec["name"]
        self.max_hp   = spec["hp"]
        self.hp       = spec["hp"]
        self.atk      = spec["atk"]
        self.xp       = spec["xp"]
        self.gold     = spec["gold"]
        self.color    = spec.get("color", (160, 80, 80))
        self.is_boss  = spec.get("boss", False)
        self.crit_chance = 0.10

        # status_effects: {"poison": {"turns": N, "dmg": D}, "stun": {"turns": 1}, ...}
        self.status_effects = {}
        # move_cooldowns: {move_name: turns_remaining}
        self.move_cooldowns = {}

    @property
    def alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)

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
                dmg       = data["dmg"]
                self.hp   = max(0, self.hp - dmg)
                results.append((eff, dmg))
            data["turns"] -= 1
            if data["turns"] <= 0:
                to_remove.append(eff)
        for eff in to_remove:
            del self.status_effects[eff]
        return results

    def is_stunned(self):
        return "stun" in self.status_effects

    def pick_move(self):
        """Choose a move for this enemy's attack. Ticks and sets cooldowns."""
        moves = ENEMY_MOVES.get(self.id)
        if not moves:
            return {"name": "Attack", "dmg_mult": 1.0, "effect": None, "cd": 0}

        # Tick all cooldowns down by 1
        for name in list(self.move_cooldowns):
            if self.move_cooldowns[name] > 0:
                self.move_cooldowns[name] -= 1

        # Available = not currently on cooldown
        available = [m for m in moves
                     if self.move_cooldowns.get(m["name"], 0) <= 0]
        if not available:
            return {"name": "Attack", "dmg_mult": 1.0, "effect": None, "cd": 0}

        # 40% chance to use a special move if one is available
        specials = [m for m in available if m["cd"] > 0]
        if specials and random.random() < 0.40:
            move = random.choice(specials)
        else:
            move = available[0]  # basic attack (cd=0)

        # Put chosen move on cooldown
        if move["cd"] > 0:
            self.move_cooldowns[move["name"]] = move["cd"]

        return move
