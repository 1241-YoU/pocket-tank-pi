#!/usr/bin/env python3
"""Minimal ST7789 240x240 SPI test for Raspberry Pi 4 + 8-pin module.

Wiring (default):
  SCL -> GPIO11 (SCLK)
  SDA -> GPIO10 (MOSI)
  CS  -> GPIO8  (CE0)
  DC  -> GPIO25
  RST -> GPIO24
  BL  -> 3.3V
  VCC -> 3.3V
  GND -> GND
"""

from __future__ import annotations

import os
import struct
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np
import pygame
import spidev
from gpiozero import DigitalOutputDevice

WIDTH = 240
HEIGHT = 240
SPI_BUS = 0
SPI_DEV = 0
SPI_HZ = 40_000_000

DC_PIN = 25
RST_PIN = 24
CS_PIN = 27

dc = DigitalOutputDevice(DC_PIN, initial_value=0)
rst = DigitalOutputDevice(RST_PIN, initial_value=1)
# CS is active-low; initial_value=False keeps it high (inactive) for active_high=False.
cs = DigitalOutputDevice(CS_PIN, active_high=False, initial_value=False)

spi = spidev.SpiDev()
spi.open(SPI_BUS, SPI_DEV)
spi.max_speed_hz = SPI_HZ
spi.mode = 0
spi.bits_per_word = 8
spi.no_cs = True  # CS is driven manually on GPIO27


def _xfer_bytes(buf) -> None:
    cs.on()
    try:
        spi.writebytes(buf)
    finally:
        cs.off()


def _xfer_bulk(buf: bytes) -> None:
    cs.on()
    try:
        if hasattr(spi, "writebytes2"):
            spi.writebytes2(buf)
        else:
            for i in range(0, len(buf), 4096):
                spi.writebytes(list(buf[i : i + 4096]))
    finally:
        cs.off()


def cmd(command: int) -> None:
    dc.off()
    _xfer_bytes([command])


def data(values) -> None:
    dc.on()
    if isinstance(values, int):
        values = [values]
    if isinstance(values, (bytes, bytearray)):
        write_bulk(values)
        return
    for i in range(0, len(values), 4096):
        _xfer_bytes(list(values[i : i + 4096]))


def write_bulk(buf: bytes) -> None:
    dc.on()
    _xfer_bulk(buf)


def set_window(x0: int, y0: int, x1: int, y1: int) -> None:
    cmd(0x2A)
    data([x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF])
    cmd(0x2B)
    data([y0 >> 8, y0 & 0xFF, y1 >> 8, y1 & 0xFF])
    cmd(0x2C)


def init_panel() -> None:
    rst.off()
    time.sleep(0.05)
    rst.on()
    time.sleep(0.12)

    cmd(0x01)  # SWRESET
    time.sleep(0.15)
    cmd(0x11)  # SLPOUT
    time.sleep(0.12)
    cmd(0x3A)  # COLMOD
    data(0x55)  # 16-bit RGB565
    cmd(0x36)  # MADCTL
    data(0x00)
    cmd(0x21)  # INVON (most 1.54" IPS panels need this)
    cmd(0x13)  # NORON
    time.sleep(0.01)
    cmd(0x29)  # DISPON
    time.sleep(0.05)
    set_window(0, 0, WIDTH - 1, HEIGHT - 1)


def fill(color: int) -> None:
    set_window(0, 0, WIDTH - 1, HEIGHT - 1)
    write_bulk(struct.pack(">H", color) * (WIDTH * HEIGHT))


def show_surface(surface: pygame.Surface) -> None:
    arr = pygame.surfarray.array3d(surface).transpose(1, 0, 2)
    r = (arr[:, :, 0].astype(np.uint16) & 0xF8) << 8
    g = (arr[:, :, 1].astype(np.uint16) & 0xFC) << 3
    b = (arr[:, :, 2].astype(np.uint16) & 0xF8) >> 3
    rgb565 = (r | g | b).astype(">u2")
    set_window(0, 0, WIDTH - 1, HEIGHT - 1)
    write_bulk(rgb565.tobytes())


def main() -> None:
    init_panel()
    for color, name in ((0xF800, "RED"), (0x07E0, "GREEN"), (0x001F, "BLUE"), (0xFFFF, "WHITE")):
        print("fill", name, flush=True)
        fill(color)
        time.sleep(0.7)

    pygame.init()
    pygame.font.init()
    surf = pygame.Surface((WIDTH, HEIGHT))
    surf.fill((0, 0, 0))
    for y in range(HEIGHT):
        c = int(40 + 180 * y / HEIGHT)
        pygame.draw.line(surf, (0, c // 2, c), (0, y), (WIDTH, y))
    font = pygame.font.Font(None, 44)
    small = pygame.font.Font(None, 24)
    text = font.render("HELLO", True, (255, 255, 255))
    sub = small.render("ST7789 240x240", True, (255, 255, 0))
    surf.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 18)))
    surf.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 28)))
    print("show pygame test pattern", flush=True)
    show_surface(surf)
    time.sleep(5)

    print("done", flush=True)


if __name__ == "__main__":
    try:
        main()
    finally:
        spi.close()
        dc.close()
        rst.close()
        cs.close()
