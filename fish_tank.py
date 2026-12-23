#!/usr/bin/env python3
"""A small 240x240 fish tank for the 25.4 mm Pepper's Ghost cube.

Run on the Pi:
    python3 fish_tank.py
Stop with Ctrl-C or `timeout 30s python3 fish_tank.py`.
"""

from __future__ import annotations

import math
import os
import random
import time

import pygame

from st7789 import ST7789

W = H = 240
MARGIN = 14
FPS = 30
DURATION = float(os.environ.get("FISH_DURATION", "30"))
FLIP_X = False
FLIP_Y = False


class Fish:
    def __init__(self) -> None:
        self.x = random.uniform(MARGIN, W - MARGIN)
        self.y = random.uniform(MARGIN + 20, H - 50)
        self.vx = random.choice((-1, 1)) * random.uniform(0.6, 1.4)
        self.vy = random.uniform(-0.25, 0.25)
        self.size = random.uniform(0.8, 1.25)
        self.color = random.choice(
            [(0, 220, 255), (255, 170, 40), (255, 80, 120), (120, 255, 140), (230, 230, 255)]
        )
        self.phase = random.uniform(0, math.tau)
        self.body_w = int(24 * self.size)
        self.body_h = int(12 * self.size)

    def update(self, dt: float, food: list[dict]) -> None:
        target = None
        best = 1e9
        for f in food:
            d = math.hypot(f["x"] - self.x, f["y"] - self.y)
            if d < best:
                best = d
                target = f
        if target is not None and best < 110:
            dx = target["x"] - self.x
            dy = target["y"] - self.y
            dist = math.hypot(dx, dy) + 0.01
            self.x += dx / dist * 1.8 * dt
            self.y += dy / dist * 1.2 * dt
            self.vx = 1 if dx >= 0 else -1
            if dist < 9:
                food.remove(target)
        else:
            self.x += self.vx * dt * 42
            self.y += math.sin(time.time() * 2.2 + self.phase) * 0.35 + self.vy

        if self.x < MARGIN:
            self.x = MARGIN
            self.vx = abs(self.vx)
        elif self.x > W - MARGIN:
            self.x = W - MARGIN
            self.vx = -abs(self.vx)
        if self.y < MARGIN + 8:
            self.y = MARGIN + 8
            self.vy = abs(self.vy)
        elif self.y > H - 34:
            self.y = H - 34
            self.vy = -abs(self.vy)

    def draw(self, surf: pygame.Surface) -> None:
        x, y = int(self.x), int(self.y)
        direction = 1 if self.vx >= 0 else -1
        bw, bh = self.body_w, self.body_h
        body = pygame.Rect(0, 0, bw, bh)
        body.center = (x, y)
        pygame.draw.ellipse(surf, self.color, body)
        # tail
        tail_x = x - direction * bw // 2
        pygame.draw.polygon(
            surf,
            self.color,
            [(tail_x, y), (tail_x - direction * 10, y - 8), (tail_x - direction * 10, y + 8)],
        )
        # fin
        pygame.draw.polygon(
            surf,
            self.color,
            [(x - 2, y - bh // 2), (x + 5, y - bh // 2 - 5), (x + 8, y - bh // 2 + 1)],
        )
        # eye
        eye_x = x + direction * (bw // 2 - 6)
        pygame.draw.circle(surf, (255, 255, 255), (eye_x, y - 2), 3)
        pygame.draw.circle(surf, (10, 10, 20), (eye_x + direction, y - 2), 1)


class Bubble:
    def __init__(self) -> None:
        self.reset(random.uniform(0, H))

    def reset(self, y: float | None = None) -> None:
        self.x = random.uniform(10, W - 10)
        self.y = H - 8 if y is None else y
        self.r = random.randint(1, 3)
        self.speed = random.uniform(12, 30)
        self.phase = random.uniform(0, math.tau)

    def update(self, dt: float) -> None:
        self.y -= self.speed * dt
        self.x += math.sin(time.time() * 3 + self.phase) * 0.15
        if self.y < 6:
            self.reset()

    def draw(self, surf: pygame.Surface) -> None:
        pygame.draw.circle(surf, (120, 220, 255), (int(self.x), int(self.y)), self.r, 1)


def draw_plants(surf: pygame.Surface, t: float) -> None:
    plants = [
        (18, 48, (0, 90, 60)),
        (42, 72, (0, 130, 80)),
        (70, 40, (0, 70, 55)),
        (170, 66, (0, 120, 75)),
        (198, 50, (0, 85, 60)),
        (222, 74, (0, 140, 90)),
    ]
    for base_x, height, color in plants:
        points = []
        for i in range(0, height, 6):
            y = H - 12 - i
            x = base_x + math.sin(t * 1.4 + i * 0.08 + base_x) * (i / height) * 7
            points.append((x, y))
        if len(points) > 1:
            pygame.draw.lines(surf, color, False, points, 3)
            for i in range(0, len(points), 8):
                pygame.draw.circle(surf, color, (int(points[i][0]), int(points[i][1])), 2)

    # sand / bottom
    pygame.draw.rect(surf, (12, 14, 18), (0, H - 12, W, 12))
    pygame.draw.line(surf, (20, 25, 32), (0, H - 12), (W, H - 12), 1)


def main() -> None:
    pygame.init()
    pygame.font.init()
    screen = pygame.Surface((W, H))
    display = ST7789(width=W, height=H, cs_pin=27, dc_pin=25, rst_pin=24, speed_hz=40_000_000)
    display.init()
    clock = pygame.time.Clock()

    fish = [Fish() for _ in range(7)]
    bubbles = [Bubble() for _ in range(18)]
    food: list[dict] = []
    last_feed = 0.0
    start = time.time()
    frames = 0
    fps_t0 = start

    # Static background: plants/sand are pre-rendered once, so the per-frame
    # cost is only fish + bubbles + food.
    background = pygame.Surface((W, H))
    background.fill((0, 0, 0))
    draw_plants(background, 0.0)

    try:
        while time.time() - start < DURATION:
            dt = min(0.05, max(0.001, 1.0 / FPS))
            now = time.time()
            if now - last_feed > 5.0:
                last_feed = now
                for _ in range(5):
                    food.append({"x": random.uniform(30, W - 30), "y": 16, "vy": random.uniform(0.5, 1.2)})

            for f in food:
                f["y"] += f["vy"] * dt * 18
            food[:] = [f for f in food if f["y"] < H - 20]

            screen.blit(background, (0, 0))
            for b in bubbles:
                b.update(dt)
                b.draw(screen)
            for f in fish:
                f.update(dt, food)
                f.draw(screen)
            for f in food:
                pygame.draw.circle(screen, (255, 240, 130), (int(f["x"]), int(f["y"])), 2)
            display.show(screen, flip_x=FLIP_X, flip_y=FLIP_Y)

            frames += 1
            if now - fps_t0 >= 5.0:
                print(f"FPS ~ {frames / (now - fps_t0):.1f}", flush=True)
                frames = 0
                fps_t0 = now
            pygame.time.delay(0)
            clock.tick(FPS)
    finally:
        display.close()
        pygame.quit()


if __name__ == "__main__":
    main()
