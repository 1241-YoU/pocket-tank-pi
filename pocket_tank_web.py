#!/usr/bin/env python3
"""Pocket Tank Lite + phone web control.

Run on the Pi:
    FISH_DURATION=3600 python3 pocket_tank_web.py

Phone (same WiFi):
    http://<pi-ip>:8080

The phone replaces the missing touchscreen: feed, light, fish status.
"""

from __future__ import annotations

import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pygame

import pocket_tank_lite as pt
from st7789 import ST7789

W, H = pt.W, pt.H
FPS = pt.FPS
DURATION = float(os.environ.get("FISH_DURATION", "3600"))
FLIP_X = pt.FLIP_X
FLIP_Y = pt.FLIP_Y
FEED_INTERVAL = 10.0
PORT = int(os.environ.get("TANK_PORT", "8080"))

STATE_LOCK = threading.Lock()
STATE = {"light": True, "food": 0, "fps": 0.0, "fish": []}
FEED_REQUESTS = 0
LIGHT_ON = True


def _fish_state(fish: list[pt.Fish]) -> list[dict]:
    out = []
    for f in fish:
        out.append(
            {
                "id": f.idx,
                "goal": f.goal,
                "species": f.species_name,
                "latin": f.species_latin,
                "hunger": round(f.hunger, 1),
                "energy": round(f.energy, 1),
                "curiosity": round(f.curiosity, 1),
                "boredom": round(f.boredom, 1),
                "stress": round(f.stress, 1),
                "trust": round(f.trust, 1),
                "color": list(f.color),
            }
        )
    return out


PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#071018">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<title>Pocket Tank</title>
<style>
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  body { margin:0; background:#071018; color:#dff6ff; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
  header { padding:18px 18px 10px; display:flex; justify-content:space-between; align-items:flex-end; }
  h1 { margin:0; font-size:22px; letter-spacing:1px; color:#8ef4ff; }
  .sub { font-size:12px; color:#6b8b9a; }
  main { padding:0 14px 24px; }
  .controls { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:14px 0 18px; }
  button { border:1px solid #14465a; background:linear-gradient(180deg,#0c2633,#081a24); color:#bff7ff;
           border-radius:16px; padding:18px 10px; font-size:18px; font-weight:700; }
  button:active { transform:scale(.97); background:#12394a; }
  button.on { border-color:#27d7e8; box-shadow:0 0 18px #0a5b6b inset; }
  .status { display:flex; gap:14px; font-size:13px; color:#8fb4c2; margin-bottom:8px; }
  .status b { color:#eafcff; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
  .card { background:#0a1c26; border:1px solid #123847; border-radius:14px; padding:10px 12px; }
  .card h3 { margin:0 0 6px; font-size:14px; color:#bdf6ff; display:flex; justify-content:space-between; }
  .goal { font-size:12px; color:#66d9e8; font-weight:400; }
  .species { font-size:11px; color:#5f8797; margin:-3px 0 7px; }
  .bar { height:6px; background:#102c39; border-radius:4px; overflow:hidden; margin:5px 0; }
  .bar span { display:block; height:100%; border-radius:4px; }
  .row { display:flex; justify-content:space-between; font-size:11px; color:#7ba0ae; }
  .dot { width:10px; height:10px; border-radius:50%; display:inline-block; margin-right:6px; vertical-align:1px; }
  footer { text-align:center; font-size:11px; color:#45616e; padding:12px; }
</style>
</head>
<body>
<header>
  <div><h1>POCKET TANK</h1><div class="sub">Pi 4 · 1.54" cube · phone control</div></div>
  <div class="sub" id="clock">--:--</div>
</header>
<main>
  <div class="status"><span>鱼 <b id="nfish">0</b></span><span>食物 <b id="nfood">0</b></span><span>FPS <b id="fps">0</b></span></div>
  <div class="controls">
    <button id="feed">喂食</button>
    <button id="light" class="on">灯光 ON</button>
  </div>
  <div class="grid" id="grid"></div>
</main>
<footer>同一 WiFi · 手机就是触摸屏</footer>
<script>
const GOAL = {seek_food:"找食", rest:"休息", explore:"探索", follow:"跟随", play:"玩耍"};
const COLORS = ["#3ee6ff","#ffb02e","#ff5f87","#7dff8c","#e6e6ff","#c178ff"];
function bar(v, color) {
  return `<div class="bar"><span style="width:${Math.max(3,Math.min(100,v*10))}%;background:${color}"></span></div>`;
}
async function refresh() {
  try {
    const r = await fetch('/api/state', {cache:'no-store'});
    const s = await r.json();
    document.getElementById('nfish').textContent = s.fish.length;
    document.getElementById('nfood').textContent = s.food;
    document.getElementById('fps').textContent = s.fps.toFixed(0);
    document.getElementById('light').textContent = s.light ? '灯光 ON' : '灯光 OFF';
    document.getElementById('light').classList.toggle('on', s.light);
    const grid = document.getElementById('grid');
    grid.innerHTML = s.fish.map(f => `
      <div class="card">
        <h3><span><i class="dot" style="background:${COLORS[f.id%6]}"></i>鱼 ${f.id+1}</span><span class="goal">${GOAL[f.goal]||f.goal}</span></h3>
        <div class="species">${f.species || ''}</div>
        <div class="row"><span>饥饿</span><span>${f.hunger.toFixed(0)}</span></div>${bar(f.hunger,'#ff9b3d')}
        <div class="row"><span>能量</span><span>${f.energy.toFixed(0)}</span></div>${bar(f.energy,'#3ee6ff')}
        <div class="row"><span>信任</span><span>${f.trust.toFixed(0)}</span></div>${bar(f.trust,'#7dff8c')}
      </div>`).join('');
  } catch(e) { console.log(e); }
}
document.getElementById('feed').onclick = async () => { await fetch('/api/feed',{method:'POST'}); refresh(); };
document.getElementById('light').onclick = async () => { await fetch('/api/light',{method:'POST'}); refresh(); };
setInterval(refresh, 1200); refresh();
setInterval(()=>{ const d=new Date(); document.getElementById('clock').textContent = d.toTimeString().slice(0,5); }, 10000);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str = "text/plain; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            with STATE_LOCK:
                body = json.dumps(STATE, ensure_ascii=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
        else:
            self._send(404, b"not found")

    def do_POST(self) -> None:
        global FEED_REQUESTS, LIGHT_ON
        if self.path == "/api/feed":
            with STATE_LOCK:
                FEED_REQUESTS += 1
            self._send(204, b"")
        elif self.path == "/api/light":
            with STATE_LOCK:
                LIGHT_ON = not LIGHT_ON
            self._send(204, b"")
        else:
            self._send(404, b"not found")

    def log_message(self, *args) -> None:
        pass


def start_server() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    print(f"WEB http://0.0.0.0:{PORT}", flush=True)


def main() -> None:
    global FEED_REQUESTS, LIGHT_ON, STATE
    pygame.init()
    pygame.font.init()
    pt.Z_SURF = pygame.font.Font(None, 16).render("z", True, (140, 220, 255))
    pt.BANG_SURF = pygame.font.Font(None, 16).render("!", True, (255, 220, 100))

    screen = pygame.Surface((W, H))
    background = pygame.Surface((W, H))
    pt.draw_background(background)
    dim = pygame.Surface((W, H), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 135))

    display = ST7789(width=W, height=H, cs_pin=27, dc_pin=25, rst_pin=24, speed_hz=40_000_000)
    display.init()
    clock = pygame.time.Clock()

    start_server()
    fish = [pt.Fish(i) for i in range(7)]
    bubbles = [pt.Bubble() for _ in range(16)]
    food: list[dict] = []
    last_feed = 0.0
    start = time.time()
    frames = 0
    fps_t0 = start
    last_state = 0.0
    fps_now = 0.0

    try:
        while time.time() - start < DURATION:
            dt = min(0.05, max(0.001, 1.0 / FPS))
            now = time.time()

            with STATE_LOCK:
                requests = FEED_REQUESTS
                FEED_REQUESTS = 0
                light = LIGHT_ON
            if requests:
                for _ in range(4 * max(1, requests)):
                    food.append({"x": random.uniform(30, W - 30), "y": 16, "vy": random.uniform(0.5, 1.1)})

            if now - last_feed > FEED_INTERVAL:
                last_feed = now
                if not food:
                    for _ in range(3):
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
            if not light:
                screen.blit(dim, (0, 0))

            display.show(screen, flip_x=FLIP_X, flip_y=FLIP_Y)

            frames += 1
            if now - fps_t0 >= 5.0:
                fps_now = frames / (now - fps_t0)
                print(f"FPS ~ {fps_now:.1f}", flush=True)
                frames = 0
                fps_t0 = now

            if now - last_state >= 0.5:
                last_state = now
                with STATE_LOCK:
                    STATE = {
                        "light": light,
                        "food": len(food),
                        "fps": fps_now,
                        "fish": _fish_state(fish),
                    }
            clock.tick(FPS)
    finally:
        display.close()
        pygame.quit()


if __name__ == "__main__":
    main()
