"""Procedural sound effects for The Bone Tower.

Generates all sounds at runtime using only stdlib (struct + io + math).
No external audio files or numpy required. Falls back silently on any error.
"""
import io
import math
import struct
import pygame

_sounds: dict = {}
_enabled = False


# ── WAV generation ────────────────────────────────────────────────────────────

def _wav(samples: list[int], sample_rate: int = 22050) -> pygame.mixer.Sound:
    """Pack a list of 16-bit signed samples into a WAV and return a Sound."""
    n = len(samples)
    buf = io.BytesIO()
    buf.write(b'RIFF')
    buf.write(struct.pack('<I', 36 + n * 2))
    buf.write(b'WAVE')
    buf.write(b'fmt ')
    buf.write(struct.pack('<IHHIIHH', 16, 1, 1, sample_rate,
                          sample_rate * 2, 2, 16))
    buf.write(b'data')
    buf.write(struct.pack('<I', n * 2))
    buf.write(struct.pack(f'<{n}h', *samples))
    buf.seek(0)
    return pygame.mixer.Sound(buf)


def _gen(freq: float, duration: float, volume: float = 0.4,
         wave: str = "square", sr: int = 22050,
         attack: float = 0.01, release: float = 0.05) -> list[int]:
    """Generate one tone as a list of 16-bit samples."""
    n   = int(sr * duration)
    att = int(sr * attack)
    rel = int(sr * release)
    out = []
    peak = int(32767 * volume)
    for i in range(n):
        t     = i / sr
        phase = (t * freq) % 1.0
        # Wave shape
        if wave == "square":
            raw = 1.0 if phase < 0.5 else -1.0
        elif wave == "triangle":
            raw = 1.0 - abs(phase * 2 - 1) * 2
        elif wave == "sine":
            raw = math.sin(2 * math.pi * freq * t)
        elif wave == "sawtooth":
            raw = 2 * phase - 1.0
        else:
            raw = 1.0 if phase < 0.5 else -1.0
        # Envelope
        if i < att:
            env = i / att
        elif i > n - rel:
            env = (n - i) / rel
        else:
            env = 1.0
        out.append(max(-32768, min(32767, int(raw * peak * env))))
    return out


def _sweep(f0: float, f1: float, duration: float, volume: float = 0.4,
           wave: str = "sine", sr: int = 22050) -> list[int]:
    """Frequency sweep from f0 to f1."""
    n   = int(sr * duration)
    rel = int(sr * 0.05)
    out = []
    peak = int(32767 * volume)
    phase_acc = 0.0
    for i in range(n):
        t    = i / n
        freq = f0 + (f1 - f0) * t
        phase_acc += freq / sr
        p = phase_acc % 1.0
        if wave == "sine":
            raw = math.sin(2 * math.pi * p)
        elif wave == "triangle":
            raw = 1.0 - abs(p * 2 - 1) * 2
        else:
            raw = 1.0 if p < 0.5 else -1.0
        env = min(1.0, (n - i) / rel) if i > n - rel else 1.0
        out.append(max(-32768, min(32767, int(raw * peak * env))))
    return out


def _concat(*parts: list[int]) -> list[int]:
    """Join multiple sample lists."""
    result = []
    for p in parts:
        result.extend(p)
    return result


# ── public API ────────────────────────────────────────────────────────────────

def init() -> None:
    """Initialise mixer and bake all sound effects."""
    global _enabled
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=1,
                              buffer=512)
        _build_sounds()
        _enabled = True
    except Exception:
        _enabled = False   # degrade gracefully


def play(name: str) -> None:
    """Play a named sound effect (silently ignored if sounds not ready)."""
    if not _enabled:
        return
    s = _sounds.get(name)
    if s:
        s.play()


def _build_sounds() -> None:
    global _sounds
    _sounds = {
        # Quiet click for each footstep
        "step": _wav(_gen(180, 0.04, volume=0.12, wave="square",
                          attack=0.002, release=0.03)),

        # Dull thud when player is hit
        "hit": _wav(_gen(110, 0.18, volume=0.45, wave="square",
                         attack=0.005, release=0.10)),

        # Bright ping on item pickup
        "pickup": _wav(_gen(740, 0.14, volume=0.35, wave="sine",
                            attack=0.005, release=0.06)),

        # Rising arpeggio on level-up (three notes)
        "levelup": _wav(_concat(
            _gen(440, 0.12, volume=0.40, wave="triangle"),
            _gen(550, 0.12, volume=0.40, wave="triangle"),
            _gen(660, 0.22, volume=0.45, wave="triangle"),
        )),

        # Aggressive low hit to announce combat
        "combat_start": _wav(_gen(90, 0.22, volume=0.55, wave="square",
                                  attack=0.002, release=0.08)),

        # Soft ding for shop
        "shop": _wav(_gen(520, 0.12, volume=0.30, wave="sine",
                          attack=0.005, release=0.06)),

        # Bell-tone for rest shrine
        "rest": _wav(_gen(660, 0.30, volume=0.30, wave="sine",
                          attack=0.01, release=0.20)),

        # Downward sweep for enemy defeat
        "enemy_defeat": _wav(_sweep(300, 120, 0.25, volume=0.40,
                                    wave="triangle")),

        # Upward whoosh for floor transition
        "stairs": _wav(_sweep(200, 600, 0.35, volume=0.35, wave="sine")),

        # Victory fanfare: rising sweep + hold
        "victory": _wav(_concat(
            _sweep(300, 800, 0.30, volume=0.50, wave="sine"),
            _gen(800, 0.40, volume=0.45, wave="triangle"),
        )),

        # Low drone for game-over
        "game_over": _wav(_sweep(300, 80, 0.60, volume=0.45,
                                 wave="triangle")),
    }
