#!/usr/bin/env python3
"""Pocket Tank Lite: a 240x240 behaviour-driven fish tank.

This is not the 14M-parameter Pocket Tank LLM. It is a small, explainable
utility-based behaviour layer designed for the Pi 4 + 1.54" ST7789 cube:

  drives: hunger, energy, curiosity, boredom, stress, trust
  goals:  seek_food, rest, explore, follow, play

Run:
    python3 pocket_tank_lite.py
    FISH_DURATION=180 python3 pocket_tank_lite.py
"""

from __future__ import annotations

import math
import os
import random
import time

import pygame

from st7789 import ST7789
from fish_sprites import SPECIES, build_sprite

W = H = 240
FPS = 30
DURATION = float(os.environ.get("FISH_DURATION", "30"))
FLIP_X = False
FLIP_Y = False
FEED_INTERVAL = 8.0

# Pre-rendered little mood markers, created in main().
Z_SURF = None
BANG_SURF = None


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


class Fish:
    def __init__(self, idx: int) -> None:
        self.idx = idx
        self.x = random.uniform(24, W - 24)
        self.y = random.uniform(30, H - 54)
        self.vx = random.choice((-1, 1)) * random.uniform(0.5, 1.0)
        self.vy = random.uniform(-0.2, 0.2)
        self.species_index = idx % len(SPECIES)
        self.species_name = SPECIES[self.species_index]["name"]
        self.species_latin = SPECIES[self.species_index]["latin"]
        self.color = SPECIES[self.species_index]["ui"]
        self.sprites = {
            1: build_sprite(self.species_index, scale=2, flip=False),
            -1: build_sprite(self.species_index, scale=2, flip=True),
        }
        self.phase = random.uniform(0, math.tau)
        self.body_w = self.sprites[1].get_width()
        self.body_h = self.sprites[1].get_height()

        # Drives, 0..10
        self.hunger = random.uniform(2.0, 6.0)
        self.energy = random.uniform(4.0, 8.0)
        self.curiosity = random.uniform(3.0, 8.0)
        self.boredom = random.uniform(0.0, 4.0)
        self.stress = random.uniform(0.0, 2.0)
        self.trust = random.uniform(2.0, 6.0)

        # Personality
        self.bold = random.uniform(0.6, 1.4)
        self.social = random.uniform(0.5, 1.5)
        self.lazy = random.uniform(0.5, 1.4)

        self.goal = "explore"
        self.goal_time = 0.0
        self.decision_timer = random.uniform(0.2, 1.0)
        self.target_x = self.x
        self.target_y = self.y
        self.target_timer = 0.0
        self.speed = 1.0
        self.eating_flash = 0.0
        self.goal_changed = 0

    def _pick_goal(self, fishes: list["Fish"], food: list[dict]) -> None:
        # Utility scores. The weights are deliberately simple and readable.
        scores = {
            "seek_food": self.hunger * 2.2 + (10 - self.energy) * 0.2,
            "rest": (10 - self.energy) * 1.6 + self.stress * 0.7 - self.hunger * 0.35,
            "explore": self.curiosity * 1.2 + self.boredom * 0.7,
            "follow": self.social * 1.4 + self.trust * 0.25 + (10 - self.stress) * 0.2,
            "play": (10 - self.boredom) * 0.15 + self.energy * 0.45 + self.bold * 0.8,
        }
        if food:
            scores["seek_food"] += 3.0
        if self.hunger > 8.0:
            scores["seek_food"] += 2.0
        if self.energy < 2.5:
            scores["rest"] += 2.0
        if self.stress > 7.0:
            scores["rest"] += 1.5

        # Small noise keeps the tank from looking deterministic.
        for key in scores:
            scores[key] += random.uniform(-0.35, 0.35)

        best = max(scores, key=scores.get)
        # Avoid immediately repeating the same goal unless it is urgent.
        if best == self.goal and self.goal_time < 1.2 and best not in ("seek_food", "rest"):
            scores.pop(best)
            best = max(scores, key=scores.get)

        if best != self.goal:
            self.goal = best
            self.goal_time = 0.0
            self.goal_changed += 1
            self.target_timer = 0.0
        self.decision_timer = random.uniform(1.0, 2.8)

    def _new_target(self, fishes: list["Fish"], food: list[dict]) -> None:
        if self.goal == "seek_food":
            if food:
                f = min(food, key=lambda p: math.hypot(p["x"] - self.x, p["y"] - self.y))
                self.target_x, self.target_y = f["x"], f["y"]
            else:
                self.target_x = random.uniform(24, W - 24)
                self.target_y = random.uniform(30, H - 58)
        elif self.goal == "rest":
            # Prefer the lower third, near a plant.
            self.target_x = random.choice((26, 54, 86, 154, 186, 214)) + random.uniform(-8, 8)
            self.target_y = random.uniform(H - 64, H - 28)
        elif self.goal == "follow":
            others = [f for f in fishes if f is not self]
            if others:
                other = random.choice(others)
                self.target_x = other.x + random.uniform(-22, 22)
                self.target_y = other.y + random.uniform(-12, 12)
            else:
                self.target_x = random.uniform(24, W - 24)
                self.target_y = random.uniform(30, H - 58)
        elif self.goal == "play":
            self.target_x = random.uniform(24, W - 24)
            self.target_y = random.uniform(26, H - 58)
        else:  # explore
            self.target_x = random.uniform(24, W - 24)
            self.target_y = random.uniform(30, H - 58)

    def update(self, dt: float, fishes: list["Fish"], food: list[dict]) -> None:
        self.goal_time += dt
        self.decision_timer -= dt
        self.target_timer -= dt
        self.eating_flash = max(0.0, self.eating_flash - dt)

        # Drives change slowly.
        self.hunger = clamp(self.hunger + dt * 0.10, 0, 10)
        self.boredom = clamp(self.boredom + dt * 0.06, 0, 10)
        self.curiosity = clamp(self.curiosity + dt * 0.03, 0, 10)
        self.trust = clamp(self.trust - dt * 0.005, 0, 10)

        if self.goal == "rest":
            self.energy = clamp(self.energy + dt * 0.22, 0, 10)
            self.stress = clamp(self.stress - dt * 0.08, 0, 10)
            self.boredom = clamp(self.boredom + dt * 0.03, 0, 10)
        elif self.goal == "play":
            self.energy = clamp(self.energy - dt * 0.16, 0, 10)
            self.boredom = clamp(self.boredom - dt * 0.35, 0, 10)
            self.stress = clamp(self.stress - dt * 0.03, 0, 10)
        else:
            self.energy = clamp(self.energy - dt * 0.035, 0, 10)

        if self.hunger > 8.0:
            self.stress = clamp(self.stress + dt * 0.05, 0, 10)
        if self.energy < 2.0:
            self.stress = clamp(self.stress + dt * 0.06, 0, 10)

        if self.decision_timer <= 0:
            self._pick_goal(fishes, food)
            self._new_target(fishes, food)

        if self.target_timer <= 0:
            self._new_target(fishes, food)
            self.target_timer = random.uniform(1.5, 4.0)

        # Move toward the target. Rest is slow; play is fast.
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy) + 0.001
        if self.goal == "rest":
            speed = 1.2
        elif self.goal == "play":
            speed = 3.2
        elif self.goal == "seek_food":
            speed = 2.4
        else:
            speed = 1.5

        if dist > 6:
            self.x += dx / dist * speed * dt * 34
            self.y += dy / dist * speed * dt * 34
            if dx > 0.5:
                self.vx = 1
            elif dx < -0.5:
                self.vx = -1
        else:
            # Arrived: hover / choose a new target soon.
            self.x += math.sin(time.time() * 2.0 + self.phase) * 0.15
            self.y += math.cos(time.time() * 1.7 + self.phase) * 0.15

        # Eat food when close.
        for f in list(food):
            if math.hypot(f["x"] - self.x, f["y"] - self.y) < 10:
                food.remove(f)
                self.hunger = clamp(self.hunger - 2.8, 0, 10)
                self.trust = clamp(self.trust + 0.35, 0, 10)
                self.boredom = clamp(self.boredom - 0.5, 0, 10)
                self.eating_flash = 0.4
                self.goal = "seek_food"
                self.goal_time = 0.0

        # Bounds; keep the fish inside the visible cube area.
        if self.x < 18:
            self.x = 18
            self.vx = 1
        elif self.x > W - 18:
            self.x = W - 18
            self.vx = -1
        if self.y < 18:
            self.y = 18
            self.vy = 1
        elif self.y > H - 30:
            self.y = H - 30
            self.vy = -1

    def draw(self, surf: pygame.Surface) -> None:
        x, y = int(self.x), int(self.y)
        direction = 1 if self.vx >= 0 else -1
        sprite = self.sprites[direction]
        rect = sprite.get_rect(center=(x, y))
        surf.blit(sprite, rect)

        # Tiny mood marker, pre-rendered.
        marker = None
        if self.goal == "rest":
            marker = Z_SURF
        elif self.hunger > 7.5:
            marker = BANG_SURF
        if marker is not None:
            surf.blit(marker, (x + 14, y - rect.height // 2 - 12))

        # A small food sparkle when eating.
        if self.eating_flash > 0:
            pygame.draw.circle(surf, (255, 255, 180), (x, y - rect.height // 2), 2)


class Bubble:
    def __init__(self) -> None:
        self.reset(random.uniform(0, H))

    def reset(self, y: float | None = None) -> None:
        self.x = random.uniform(10, W - 10)
        self.y = H - 8 if y is None else y
        self.r = random.randint(1, 3)
        self.speed = random.uniform(10, 26)
        self.phase = random.uniform(0, math.tau)

    def update(self, dt: float) -> None:
        self.y -= self.speed * dt
        self.x += math.sin(time.time() * 3 + self.phase) * 0.15
        if self.y < 6:
            self.reset()

    def draw(self, surf: pygame.Surface) -> None:
        pygame.draw.circle(surf, (120, 220, 255), (int(self.x), int(self.y)), self.r, 1)


def draw_background(surf: pygame.Surface) -> None:
    surf.fill((0, 0, 0))
    plants = [
        (18, 48, (0, 90, 60)),
        (42, 72, (0, 130, 80)),
        (70, 40, (0, 70, 55)),
        (170, 66, (0, 120, 75)),
        (198, 50, (0, 85, 60)),
        (222, 74, (0, 140, 90)),
    ]
    t = 0.0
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
    pygame.draw.rect(surf, (12, 14, 18), (0, H - 12, W, 12))
    pygame.draw.line(surf, (20, 25, 32), (0, H - 12), (W, H - 12), 1)


def main() -> None:
    global Z_SURF, BANG_SURF
    pygame.init()
    pygame.font.init()
    Z_SURF = pygame.font.Font(None, 16).render("z", True, (140, 220, 255))
    BANG_SURF = pygame.font.Font(None, 16).render("!", True, (255, 220, 100))

    screen = pygame.Surface((W, H))
    background = pygame.Surface((W, H))
    draw_background(background)

    display = ST7789(width=W, height=H, cs_pin=27, dc_pin=25, rst_pin=24, speed_hz=40_000_000)
    display.init()
    clock = pygame.time.Clock()

    fish = [Fish(i) for i in range(7)]
    bubbles = [Bubble() for _ in range(16)]
    food: list[dict] = []
    last_feed = 0.0
    start = time.time()
    frames = 0
    fps_t0 = start
    last_status = 0.0

    try:
        while time.time() - start < DURATION:
            dt = min(0.05, max(0.001, 1.0 / FPS))
            now = time.time()
            if now - last_feed > FEED_INTERVAL:
                last_feed = now
                for _ in range(4):
                    food.append({"x": random.uniform(30, W - 30), "y": 16, "vy": random.uniform(0.5, 1.1)})

            for f in food:
                f["y"] += f["vy"] * dt * 18
            food[:] = [f for f in food if f["y"] < H - 22]

            screen.blit(background, (0, 0))
            for b in bubbles:
                b.update(dt)
                b.draw(screen)
            for f in fish:
                f.update(dt, fish, food)
                f.draw(screen)
            for f in food:
                pygame.draw.circle(screen, (255, 240, 130), (int(f["x"]), int(f["y"])), 2)

            display.show(screen, flip_x=FLIP_X, flip_y=FLIP_Y)

            frames += 1
            if now - fps_t0 >= 5.0:
                print(f"FPS ~ {frames / (now - fps_t0):.1f}", flush=True)
                frames = 0
                fps_t0 = now
            if now - last_status >= 10.0:
                last_status = now
                summary = ", ".join(f"{f.goal}(h{f.hunger:.0f}/e{f.energy:.0f})" for f in fish[:4])
                print("goals:", summary, flush=True)
            clock.tick(FPS)
    finally:
        display.close()
        pygame.quit()


if __name__ == "__main__":
    main()
