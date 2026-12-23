#!/usr/bin/env python3
"""ST7789 240x240 SPI driver for Raspberry Pi 4.

Wiring used here:
  SCL -> GPIO11 (SCLK)
  SDA -> GPIO10 (MOSI)
  CS  -> GPIO27 (software chip select)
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


class ST7789:
    def __init__(
        self,
        width: int = 240,
        height: int = 240,
        cs_pin: int = 27,
        dc_pin: int = 25,
        rst_pin: int = 24,
        spi_bus: int = 0,
        spi_dev: int = 0,
        speed_hz: int = 40_000_000,
    ) -> None:
        self.width = width
        self.height = height
        self.dc = DigitalOutputDevice(dc_pin, initial_value=0)
        self.rst = DigitalOutputDevice(rst_pin, initial_value=1)
        # Active-low CS; initial_value=False => high (inactive)
        self.cs = DigitalOutputDevice(cs_pin, active_high=False, initial_value=False)
        self.spi = spidev.SpiDev()
        self.spi.open(spi_bus, spi_dev)
        self.spi.max_speed_hz = speed_hz
        self.spi.mode = 0
        self.spi.bits_per_word = 8
        self.spi.no_cs = True

    def _xfer(self, buf) -> None:
        self.cs.on()
        try:
            self.spi.writebytes(buf)
        finally:
            self.cs.off()

    def _xfer_bulk(self, buf: bytes) -> None:
        self.cs.on()
        try:
            if hasattr(self.spi, "writebytes2"):
                self.spi.writebytes2(buf)
            else:
                for i in range(0, len(buf), 4096):
                    self.spi.writebytes(list(buf[i : i + 4096]))
        finally:
            self.cs.off()

    def cmd(self, command: int) -> None:
        self.dc.off()
        self._xfer([command])

    def data(self, values) -> None:
        self.dc.on()
        if isinstance(values, int):
            values = [values]
        if isinstance(values, (bytes, bytearray)):
            self._xfer_bulk(values)
            return
        for i in range(0, len(values), 4096):
            self._xfer(list(values[i : i + 4096]))

    def set_window(self, x0: int, y0: int, x1: int, y1: int) -> None:
        self.cmd(0x2A)
        self.data([x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF])
        self.cmd(0x2B)
        self.data([y0 >> 8, y0 & 0xFF, y1 >> 8, y1 & 0xFF])
        self.cmd(0x2C)

    def init(self) -> None:
        self.rst.off()
        time.sleep(0.05)
        self.rst.on()
        time.sleep(0.12)
        self.cmd(0x01)  # SWRESET
        time.sleep(0.15)
        self.cmd(0x11)  # SLPOUT
        time.sleep(0.12)
        self.cmd(0x3A)  # COLMOD
        self.data(0x55)  # 16-bit RGB565
        self.cmd(0x36)  # MADCTL
        self.data(0x00)
        self.cmd(0x21)  # INVON
        self.cmd(0x13)  # NORON
        time.sleep(0.01)
        self.cmd(0x29)  # DISPON
        time.sleep(0.05)
        self.set_window(0, 0, self.width - 1, self.height - 1)

    def fill(self, color: int) -> None:
        self.set_window(0, 0, self.width - 1, self.height - 1)
        self.dc.on()
        self._xfer_bulk(struct.pack(">H", color) * (self.width * self.height))

    def show(self, surface: pygame.Surface, flip_x: bool = False, flip_y: bool = False) -> None:
        if flip_x or flip_y:
            surface = pygame.transform.flip(surface, flip_x, flip_y)
        arr = pygame.surfarray.array3d(surface).transpose(1, 0, 2)
        r = (arr[:, :, 0].astype(np.uint16) & 0xF8) << 8
        g = (arr[:, :, 1].astype(np.uint16) & 0xFC) << 3
        b = (arr[:, :, 2].astype(np.uint16) & 0xF8) >> 3
        rgb565 = (r | g | b).astype(">u2")
        self.set_window(0, 0, self.width - 1, self.height - 1)
        self.dc.on()
        self._xfer_bulk(rgb565.tobytes())

    def close(self) -> None:
        self.spi.close()
        self.dc.close()
        self.rst.close()
        self.cs.close()
