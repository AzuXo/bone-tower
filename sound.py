"""Sound system stub — placeholder until audio assets are added."""
import pygame


def init():
    try:
        pygame.mixer.init()
    except Exception:
        pass


def play(name):
    """Play a named sound effect. No-op until .wav files are added."""
    pass


def play_music(name, loop=True):
    """Play background music. No-op until .ogg files are added."""
    pass


def stop_music():
    pass
