"""Enemy entity built from data."""
from data import ENEMIES


class Enemy:
    def __init__(self, enemy_id):
        spec = ENEMIES[enemy_id]
        self.id = enemy_id
        self.name = spec["name"]
        self.max_hp = spec["hp"]
        self.hp = spec["hp"]
        self.atk = spec["atk"]
        self.xp = spec["xp"]
        self.gold = spec["gold"]
        self.color = spec.get("color", (160, 80, 80))
        self.is_boss = spec.get("boss", False)

    @property
    def alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)
