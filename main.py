"""The Bone Tower — top-down RPG entry point."""
import sys
import pygame
from menu import MenuScreen
from world import WorldScreen, FLOOR_NAMES
from combat_screen import CombatScreen
from player import Player
from entities import Enemy
from save import save_game, load_game, delete_save
from data import ITEMS, SHOP
import sound

WIN_W, WIN_H = 960, 640
FPS = 60

# Colors
BG     = (12, 10, 8)
TEXT   = (232, 224, 208)
ACCENT = (201, 162, 39)
MUTED  = (120, 108, 90)
GOOD   = (140, 208, 128)
BAD    = (224, 112, 112)
PANEL  = (30, 24, 18)
BORDER = (70, 58, 44)


def _fade(screen, clock, to_black: bool, steps: int = 18, fps: int = 60):
    """Fade the current screen to black (to_black=True) or from black (False)."""
    overlay = pygame.Surface(screen.get_size())
    overlay.fill((0, 0, 0))
    snapshot = screen.copy()
    for i in range(steps + 1):
        t = i / steps
        alpha = int(255 * (t if to_black else 1 - t))
        overlay.set_alpha(alpha)
        screen.blit(snapshot, (0, 0))
        screen.blit(overlay, (0, 0))
        pygame.display.flip()
        clock.tick(fps)


def main():
    pygame.init()
    sound.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("The Bone Tower")
    clock = pygame.time.Clock()

    state   = "menu"
    player  = None
    world   = None
    combat  = None
    pending = None   # MapEnemy currently being fought
    overlay = None   # "shop" | "inventory" | "game_over" | "victory"
    shop_msg = ""

    menu = MenuScreen(screen)
    fn   = pygame.font.SysFont("consolas", 15, bold=True)
    fsm  = pygame.font.SysFont("consolas", 12)

    def start_new(name):
        nonlocal player, world, state
        player = Player(name)
        world  = WorldScreen(screen, player, floor=0)
        state  = "overworld"

    def load_continue():
        nonlocal player, world, state
        data = load_game()
        if not data:
            return
        player = Player.from_dict(data["player"])
        world  = WorldScreen(screen, player,
                             floor=data["floor"],
                             px=data["x"], py=data["y"],
                             defeated=data["defeated"])
        state  = "overworld"

    def do_save():
        save_game(player, world.floor, world.px, world.py,
                  world.defeated_state())

    # ── shop overlay ─────────────────────────────────────────────────────
    shop_selected = [0]

    def draw_shop():
        sw, sh = screen.get_size()
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        screen.blit(ov, (0, 0))

        pw, ph = 500, 420
        px_ = (sw - pw) // 2; py_ = (sh - ph) // 2
        pygame.draw.rect(screen, PANEL, (px_, py_, pw, ph), border_radius=6)
        pygame.draw.rect(screen, BORDER, (px_, py_, pw, ph), 2, border_radius=6)

        title = fn.render("Merchant", True, ACCENT)
        screen.blit(title, (px_ + pw // 2 - title.get_width() // 2, py_ + 12))

        gold_s = fsm.render(f"Gold: {player.gold}", True, TEXT)
        screen.blit(gold_s, (px_ + 20, py_ + 42))

        items = list(SHOP.items())
        for i, (iid, price) in enumerate(items):
            it  = ITEMS[iid]
            sel = (i == shop_selected[0])
            col = ACCENT if sel else TEXT
            prefix = "▶ " if sel else "  "
            row = fn.render(f"{prefix}{it['name']}  —  {price}g", True, col)
            screen.blit(row, (px_ + 20, py_ + 75 + i * 34))
            desc = fsm.render(it["desc"], True, MUTED)
            screen.blit(desc, (px_ + 40, py_ + 95 + i * 34))

        hint = fsm.render("↑↓ Select   Enter Buy   Esc Close", True, MUTED)
        screen.blit(hint, (px_ + pw // 2 - hint.get_width() // 2, py_ + ph - 30))

        if shop_msg:
            ms = fn.render(shop_msg, True, GOOD)
            screen.blit(ms, (px_ + pw // 2 - ms.get_width() // 2, py_ + ph - 54))

    def handle_shop(event):
        nonlocal overlay, shop_msg
        if event.type != pygame.KEYDOWN:
            return
        items = list(SHOP.items())
        if event.key in (pygame.K_UP, pygame.K_w):
            shop_selected[0] = (shop_selected[0] - 1) % len(items)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            shop_selected[0] = (shop_selected[0] + 1) % len(items)
        elif event.key == pygame.K_RETURN:
            iid, price = items[shop_selected[0]]
            if player.gold >= price:
                player.gold -= price
                player.add_item(iid)
                shop_msg = f"Bought {ITEMS[iid]['name']}!"
            else:
                shop_msg = "Not enough gold."
        elif event.key == pygame.K_ESCAPE:
            overlay = None
            shop_msg = ""

    # ── inventory overlay ─────────────────────────────────────────────────
    inv_selected = [0]

    def draw_inventory():
        sw, sh = screen.get_size()
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        screen.blit(ov, (0, 0))

        pw, ph = 520, 460
        px_ = (sw - pw) // 2; py_ = (sh - ph) // 2
        pygame.draw.rect(screen, PANEL, (px_, py_, pw, ph), border_radius=6)
        pygame.draw.rect(screen, BORDER, (px_, py_, pw, ph), 2, border_radius=6)

        title = fn.render("Inventory", True, ACCENT)
        screen.blit(title, (px_ + pw // 2 - title.get_width() // 2, py_ + 12))

        w_name = ITEMS[player.weapon]["name"] if player.weapon else "fists"
        a_name = ITEMS[player.armor]["name"]  if player.armor  else "none"
        equipped = fsm.render(f"Weapon: {w_name}   Armor: {a_name}", True, MUTED)
        screen.blit(equipped, (px_ + 20, py_ + 44))

        inv = player.inventory
        if not inv:
            empty = fn.render("(empty)", True, MUTED)
            screen.blit(empty, (px_ + pw // 2 - empty.get_width() // 2, py_ + 180))
        else:
            for i, iid in enumerate(inv):
                it  = ITEMS[iid]
                sel = (i == inv_selected[0])
                col = ACCENT if sel else TEXT
                prefix = "▶ " if sel else "  "
                action = "Equip" if it["kind"] in ("weapon", "armor") else "Use"
                row = fn.render(
                    f"{prefix}{it['name']}  [{it['kind']}, +{it['power']}]  [{action}]",
                    True, col)
                screen.blit(row, (px_ + 20, py_ + 75 + i * 32))

        hint = fsm.render("↑↓ Select   Enter Equip/Use   Esc Close", True, MUTED)
        screen.blit(hint, (px_ + pw // 2 - hint.get_width() // 2, py_ + ph - 28))

    def handle_inventory(event):
        nonlocal overlay
        if event.type != pygame.KEYDOWN:
            return
        inv = player.inventory
        if event.key in (pygame.K_UP, pygame.K_w):
            if inv: inv_selected[0] = (inv_selected[0] - 1) % len(inv)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            if inv: inv_selected[0] = (inv_selected[0] + 1) % len(inv)
        elif event.key == pygame.K_RETURN and inv:
            iid = inv[inv_selected[0] % len(inv)]
            kind = ITEMS[iid]["kind"]
            if kind in ("weapon", "armor"):
                player.equip(iid)
                inv_selected[0] = min(inv_selected[0], max(0, len(player.inventory) - 1))
            elif kind == "potion":
                healed = player.heal(ITEMS[iid]["power"])
                player.remove_item(iid)
                inv_selected[0] = min(inv_selected[0], max(0, len(player.inventory) - 1))
        elif event.key == pygame.K_ESCAPE:
            overlay = None

    # ── end screens ───────────────────────────────────────────────────────
    def draw_game_over():
        screen.fill((8, 4, 4))
        sw, sh = screen.get_size()
        t1 = pygame.font.SysFont("consolas", 48, bold=True).render("YOU DIED", True, BAD)
        t2 = fn.render(f"Reached Floor {world.floor + 1}: {FLOOR_NAMES[world.floor]}", True, MUTED)
        t3 = fsm.render("Press Enter to return to menu", True, MUTED)
        screen.blit(t1, (sw // 2 - t1.get_width() // 2, sh // 2 - 80))
        screen.blit(t2, (sw // 2 - t2.get_width() // 2, sh // 2))
        screen.blit(t3, (sw // 2 - t3.get_width() // 2, sh // 2 + 50))

    def draw_victory():
        screen.fill((10, 8, 4))
        sw, sh = screen.get_size()
        t1 = pygame.font.SysFont("consolas", 42, bold=True).render("VICTORY!", True, ACCENT)
        t2 = fn.render(f"{player.name}  —  Lv {player.level}  —  {player.gold} gold", True, TEXT)
        t3 = fsm.render("The Ancient Dragon is slain. The tower is yours.", True, MUTED)
        t4 = fsm.render("Press Enter to return to menu", True, MUTED)
        screen.blit(t1, (sw // 2 - t1.get_width() // 2, sh // 2 - 100))
        screen.blit(t2, (sw // 2 - t2.get_width() // 2, sh // 2 - 40))
        screen.blit(t3, (sw // 2 - t3.get_width() // 2, sh // 2 + 10))
        screen.blit(t4, (sw // 2 - t4.get_width() // 2, sh // 2 + 60))

    # ── main loop ────────────────────────────────────────────────────────
    while True:
        dt = clock.tick(FPS)
        keys = pygame.key.get_pressed()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if state == "overworld":
                    do_save()
                pygame.quit(); sys.exit()

            if state == "menu":
                result = menu.handle(event)
                if result == "new":
                    start_new(menu.player_name)
                elif result == "continue":
                    load_continue()

            elif state == "overworld":
                if overlay == "shop":
                    handle_shop(event)
                elif overlay == "inventory":
                    handle_inventory(event)
                else:
                    r = world.handle(event)
                    if r and r[0] == "inventory":
                        overlay = "inventory"
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        do_save()
                        pygame.quit(); sys.exit()

            elif state == "combat":
                result = combat.handle(event)
                if result == "won":
                    world.enemy_defeated(pending)
                    sound.play("enemy_defeat")
                    do_save()
                    state = "overworld"
                elif result == "fled":
                    state = "overworld"
                elif result == "dead":
                    delete_save()
                    sound.play("game_over")
                    state = "overworld"
                    overlay = "game_over"

            elif state == "overworld" and overlay == "game_over":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    overlay = None
                    state   = "menu"
                    menu    = MenuScreen(screen)

            elif state == "overworld" and overlay == "victory":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    overlay = None
                    state   = "menu"
                    menu    = MenuScreen(screen)
                    delete_save()

        # ── update ───────────────────────────────────────────────────────
        if state == "menu":
            menu.update(dt)

        elif state == "overworld" and overlay is None:
            result = world.update(dt, keys)
            if result:
                kind = result[0]
                if kind in ("combat", "combat_random"):
                    map_enemy = result[1]
                    pending   = map_enemy
                    enemy_obj = Enemy(map_enemy.enemy_id)
                    combat    = CombatScreen(screen, player, enemy_obj)
                    sound.play("combat_start")
                    state     = "combat"
                elif kind == "shop":
                    sound.play("shop")
                    overlay = "shop"
                elif kind == "pickup":
                    sound.play("pickup")
                elif kind == "rest":
                    sound.play("rest")
                elif kind == "next_floor":
                    nf = world.floor + 1
                    if nf >= 3:
                        sound.play("victory")
                        overlay = "victory"
                    else:
                        sound.play("stairs")
                        _fade(screen, clock, to_black=True)
                        world.go_to_floor(nf, "down")
                        do_save()
                        _fade(screen, clock, to_black=False)
                elif kind == "prev_floor":
                    sound.play("stairs")
                    _fade(screen, clock, to_black=True)
                    world.go_to_floor(world.floor - 1, "up")
                    do_save()
                    _fade(screen, clock, to_black=False)
                elif kind == "inventory":
                    overlay = "inventory"

        elif state == "combat":
            combat.update(dt)

        # ── draw ─────────────────────────────────────────────────────────
        screen.fill(BG)

        if state == "menu":
            menu.draw()
        elif state == "overworld":
            world.draw()
            if overlay == "shop":
                draw_shop()
            elif overlay == "inventory":
                draw_inventory()
            elif overlay == "game_over":
                draw_game_over()
            elif overlay == "victory":
                draw_victory()
        elif state == "combat":
            world.draw()
            combat.draw()

        pygame.display.flip()


if __name__ == "__main__":
    main()
