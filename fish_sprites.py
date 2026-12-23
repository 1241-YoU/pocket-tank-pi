#!/usr/bin/env python3
"""Pixel-art fish sprites for the 1.54" Pocket Tank cube.

The reference is a set of perler-bead / pixel-art fish plates.  These are
original low-resolution sprites drawn on a 24x12 canvas and scaled with
nearest-neighbour, so they read as chunky pixels on the 240x240 panel.
"""

from __future__ import annotations

import pygame

CANVAS_W = 24
CANVAS_H = 12
OUTLINE = (7, 11, 17)

SPECIES = [
    {
        "name": "蓝鳍金枪鱼",
        "latin": "Thunnus thynnus",
        "shape": "tuna",
        "back": (18, 45, 110),
        "body": (55, 115, 180),
        "belly": (220, 235, 245),
        "accent": (255, 205, 50),
        "fin": (20, 70, 150),
        "ui": (60, 160, 230),
    },
    {
        "name": "黄鳍金枪鱼",
        "latin": "Thunnus albacares",
        "shape": "tuna",
        "back": (25, 55, 120),
        "body": (70, 130, 185),
        "belly": (235, 240, 245),
        "accent": (255, 200, 30),
        "fin": (255, 180, 20),
        "ui": (255, 190, 50),
    },
    {
        "name": "欧洲沙丁鱼",
        "latin": "Sardina pilchardus",
        "shape": "small",
        "back": (30, 90, 150),
        "body": (165, 205, 225),
        "belly": (240, 248, 252),
        "accent": (70, 140, 200),
        "fin": (120, 180, 215),
        "ui": (150, 210, 235),
    },
    {
        "name": "大西洋鲑",
        "latin": "Salmo salar",
        "shape": "tuna",
        "back": (30, 70, 110),
        "body": (175, 195, 205),
        "belly": (245, 245, 245),
        "accent": (235, 120, 130),
        "fin": (200, 120, 130),
        "ui": (240, 130, 140),
    },
    {
        "name": "溪红点鳟",
        "latin": "Salvelinus fontinalis",
        "shape": "trout",
        "back": (55, 85, 55),
        "body": (130, 150, 100),
        "belly": (220, 220, 190),
        "accent": (50, 60, 40),
        "fin": (225, 145, 70),
        "ui": (170, 190, 110),
    },
    {
        "name": "河鲈",
        "latin": "Perca fluviatilis",
        "shape": "perch",
        "back": (65, 95, 40),
        "body": (190, 180, 80),
        "belly": (230, 220, 160),
        "accent": (45, 55, 30),
        "fin": (240, 140, 60),
        "ui": (220, 190, 80),
    },
    {
        "name": "白斑狗鱼",
        "latin": "Esox lucius",
        "shape": "pike",
        "back": (35, 80, 50),
        "body": (95, 140, 90),
        "belly": (200, 210, 170),
        "accent": (220, 230, 180),
        "fin": (180, 120, 60),
        "ui": (120, 170, 100),
    },
    {
        "name": "欧洲鳇",
        "latin": "Acipenser sturio",
        "shape": "sturgeon",
        "back": (75, 80, 85),
        "body": (150, 155, 160),
        "belly": (210, 210, 205),
        "accent": (100, 100, 105),
        "fin": (120, 120, 125),
        "ui": (170, 175, 180),
    },
]


def _tuna(s: pygame.Surface, sp: dict) -> None:
    # tail, dorsal, pectoral behind the body
    pygame.draw.polygon(s, sp["fin"], [(5, 3), (0, 6), (5, 9)])
    pygame.draw.polygon(s, sp["fin"], [(9, 3), (12, 0), (15, 3)])
    pygame.draw.polygon(s, sp["fin"], [(11, 8), (15, 10), (10, 9)])

    pygame.draw.ellipse(s, OUTLINE, (3, 2, 19, 9))
    pygame.draw.ellipse(s, sp["body"], (4, 3, 18, 7))
    pygame.draw.ellipse(s, sp["back"], (5, 3, 16, 4))
    pygame.draw.ellipse(s, sp["belly"], (5, 7, 16, 3))
    pygame.draw.line(s, sp["accent"], (6, 6), (18, 6), 1)
    for x in (6, 8, 10):
        pygame.draw.rect(s, sp["accent"], (x, 2, 1, 1))
        pygame.draw.rect(s, sp["accent"], (x, 8, 1, 1))
    pygame.draw.rect(s, (245, 250, 255), (18, 4, 2, 2))
    pygame.draw.rect(s, (8, 10, 16), (19, 4, 1, 1))


def _small(s: pygame.Surface, sp: dict) -> None:
    pygame.draw.polygon(s, sp["fin"], [(7, 3), (4, 6), (7, 9)])
    pygame.draw.polygon(s, sp["fin"], [(10, 4), (12, 2), (14, 4)])
    pygame.draw.ellipse(s, OUTLINE, (6, 3, 17, 8))
    pygame.draw.ellipse(s, sp["body"], (7, 4, 15, 6))
    pygame.draw.ellipse(s, sp["back"], (8, 4, 13, 3))
    pygame.draw.ellipse(s, sp["belly"], (8, 7, 13, 2))
    pygame.draw.line(s, sp["accent"], (9, 6), (19, 6), 1)
    pygame.draw.rect(s, (245, 250, 255), (18, 5, 2, 2))
    pygame.draw.rect(s, (8, 10, 16), (19, 5, 1, 1))


def _long(s: pygame.Surface, sp: dict, snout: bool = False) -> None:
    pygame.draw.polygon(s, sp["fin"], [(3, 3), (0, 6), (3, 9)])
    pygame.draw.polygon(s, sp["fin"], [(13, 4), (16, 2), (19, 4)])
    pygame.draw.ellipse(s, OUTLINE, (1, 3, 21, 8))
    pygame.draw.ellipse(s, sp["body"], (2, 4, 19, 6))
    pygame.draw.ellipse(s, sp["back"], (3, 4, 17, 3))
    pygame.draw.ellipse(s, sp["belly"], (3, 7, 17, 2))
    pygame.draw.line(s, sp["accent"], (4, 6), (19, 6), 1)
    if snout:
        pygame.draw.rect(s, sp["body"], (20, 5, 3, 2))
        pygame.draw.rect(s, (245, 250, 255), (20, 5, 1, 1))
        pygame.draw.rect(s, (8, 10, 16), (20, 6, 1, 1))
    else:
        pygame.draw.rect(s, (245, 250, 255), (20, 5, 2, 2))
        pygame.draw.rect(s, (8, 10, 16), (21, 5, 1, 1))


def _trout(s: pygame.Surface, sp: dict) -> None:
    _tuna(s, sp)
    for x, y in ((8, 4), (10, 5), (12, 4), (14, 5), (9, 7), (13, 7)):
        pygame.draw.rect(s, sp["accent"], (x, y, 1, 1))
    pygame.draw.rect(s, sp["fin"], (7, 6, 2, 2))


def _perch(s: pygame.Surface, sp: dict) -> None:
    _tuna(s, sp)
    for x in (8, 11, 14):
        pygame.draw.line(s, sp["accent"], (x, 4), (x, 9), 1)
    pygame.draw.rect(s, sp["fin"], (7, 6, 2, 2))


def _pike(s: pygame.Surface, sp: dict) -> None:
    _long(s, sp)
    for x, y in ((7, 5), (9, 6), (11, 4), (13, 5), (15, 6), (17, 4)):
        pygame.draw.rect(s, sp["accent"], (x, y, 1, 1))
    pygame.draw.rect(s, sp["fin"], (5, 6, 2, 2))


def build_sprite(index: int, scale: int = 2, flip: bool = False) -> pygame.Surface:
    sp = SPECIES[index]
    s = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
    shape = sp["shape"]
    if shape == "small":
        _small(s, sp)
    elif shape == "pike":
        _pike(s, sp)
    elif shape == "sturgeon":
        _long(s, sp, snout=True)
    elif shape == "trout":
        _trout(s, sp)
    elif shape == "perch":
        _perch(s, sp)
    else:
        _tuna(s, sp)
    out = pygame.transform.scale(s, (CANVAS_W * scale, CANVAS_H * scale))
    if flip:
        out = pygame.transform.flip(out, True, False)
    return out
