"""main.py — Punto de entrada de GEOMETRIX.   Ejecutar:  python main.py"""
import sys


def main():
    try:
        import pygame  # noqa: F401
    except ImportError:
        print("Falta Pygame. Instálalo con:  pip install pygame")
        sys.exit(1)
    from motor_juego import Juego
    Juego().ejecutar()


if __name__ == "__main__":
    main()
