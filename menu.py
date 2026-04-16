"""Start menu: New Game / Continue + name entry."""
import pygame
from save import has_save

BG     = (12, 10, 8)
TEXT   = (232, 224, 208)
MUTED  = (120, 108, 90)
ACCENT = (201, 162, 39)
SEL    = (240, 200, 80)
PANEL  = (30, 24, 18)
BORDER = (70, 58, 44)

STARS = [(x * 137 % 960, x * 97 % 540) for x in range(120)]


class MenuScreen:
    def __init__(self, surf):
        self.surf        = surf
        self.selected    = 0          # 0=New Game, 1=Continue
        self.state       = "menu"     # menu | name_input
        self.player_name = ""
        self.cursor_blink = 0
        self._init_fonts()

    def _init_fonts(self):
        self.f_title = pygame.font.SysFont("consolas", 42, bold=True)
        self.f_sub   = pygame.font.SysFont("consolas", 16)
        self.f_menu  = pygame.font.SysFont("consolas", 22, bold=True)
        self.f_hint  = pygame.font.SysFont("consolas", 13)

    def handle(self, event):
        if self.state == "menu":
            return self._menu_input(event)
        elif self.state == "name_input":
            return self._name_input(event)
        return None

    def _menu_input(self, event):
        if event.type != pygame.KEYDOWN:
            return None

        options = ["new", "continue"] if has_save() else ["new"]
        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(options)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(options)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            choice = options[self.selected % len(options)]
            if choice == "new":
                self.state = "name_input"
                self.player_name = ""
            else:
                return "continue"
        return None

    def _name_input(self, event):
        if event.type != pygame.KEYDOWN:
            return None

        if event.key == pygame.K_RETURN and self.player_name.strip():
            self.player_name = self.player_name.strip()
            return "new"
        elif event.key == pygame.K_ESCAPE:
            self.state = "menu"
        elif event.key == pygame.K_BACKSPACE:
            self.player_name = self.player_name[:-1]
        elif len(self.player_name) < 16 and event.unicode.isprintable():
            self.player_name += event.unicode
        return None

    def update(self, dt):
        self.cursor_blink = (self.cursor_blink + dt) % 1000

    def draw(self):
        sw, sh = self.surf.get_size()
        self.surf.fill(BG)

        # Stars
        for sx, sy in STARS:
            pygame.draw.circle(self.surf, (60, 52, 44), (sx, sy), 1)

        # Title
        title = self.f_title.render("THE BONE TOWER", True, ACCENT)
        self.surf.blit(title, (sw // 2 - title.get_width() // 2, 100))

        sub = self.f_sub.render("A classic fantasy dungeon RPG", True, MUTED)
        self.surf.blit(sub, (sw // 2 - sub.get_width() // 2, 155))

        # Separator
        pygame.draw.line(self.surf, BORDER,
                         (sw // 2 - 200, 185), (sw // 2 + 200, 185), 1)

        if self.state == "menu":
            self._draw_menu(sw, sh)
        elif self.state == "name_input":
            self._draw_name_input(sw, sh)

        # Bottom hint
        hint = self.f_hint.render("↑↓ Navigate   Enter Select", True, MUTED)
        self.surf.blit(hint, (sw // 2 - hint.get_width() // 2, sh - 40))

    def _draw_menu(self, sw, sh):
        options = [("New Game", True), ("Continue", has_save())]
        start_y = 240
        for i, (label, enabled) in enumerate(options):
            is_sel = (i == self.selected % len([o for o in options if o[1]
                                                or i < 1]))
            # Re-derive properly
            avail = [j for j, (_, en) in enumerate(options) if en]
            is_sel = (i in avail and avail.index(i) == self.selected % len(avail))

            if not enabled:
                color = (60, 52, 44)
            elif is_sel:
                color = SEL
            else:
                color = TEXT

            if is_sel and enabled:
                marker = self.f_menu.render("▶ ", True, ACCENT)
                self.surf.blit(marker, (sw // 2 - 120, start_y + i * 56))

            txt = self.f_menu.render(label, True, color)
            self.surf.blit(txt, (sw // 2 - 100, start_y + i * 56))

            if not enabled:
                no = self.f_hint.render("(no save found)", True, MUTED)
                self.surf.blit(no, (sw // 2 - 100, start_y + i * 56 + 28))

    def _draw_name_input(self, sw, sh):
        prompt = self.f_menu.render("Enter your name:", True, TEXT)
        self.surf.blit(prompt, (sw // 2 - prompt.get_width() // 2, 240))

        # Input box
        bw, bh = 320, 44
        bx = sw // 2 - bw // 2
        by = 290
        pygame.draw.rect(self.surf, PANEL, (bx, by, bw, bh), border_radius=4)
        pygame.draw.rect(self.surf, BORDER, (bx, by, bw, bh), 2, border_radius=4)

        cursor = "|" if self.cursor_blink < 500 else ""
        display = self.player_name + cursor
        nt = self.f_menu.render(display, True, ACCENT)
        self.surf.blit(nt, (bx + 12, by + 8))

        hint = self.f_hint.render("Press Enter to begin", True, MUTED)
        self.surf.blit(hint, (sw // 2 - hint.get_width() // 2, 348))
