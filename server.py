"""
Motion Gun Controller - PC server
Receives phone orientation + fire events over WebSocket and renders
a live aim reticle in a pygame window.

Run:
    pip install websockets pygame
    python server.py
Then connect your phone's browser page to ws://<THIS-PC-IP>:8765
"""

import asyncio
import json
import threading
import time

import pygame
import websockets

WIDTH, HEIGHT = 900, 600
PORT = 8765

# --- Shared state between the asyncio server thread and the pygame loop ---
state = {
    "yaw": 0.0,
    "pitch": 0.0,
    "roll": 0.0,
    "connected": False,
    "shots": 0,
    "last_fire_time": 0.0,
    "recoil": 0.0,
    "smoothed_x": WIDTH / 2,
    "smoothed_y": HEIGHT / 2,
    "yaw_ref": None,   # captured on first sample so "straight ahead" = center
}
state_lock = threading.Lock()

SMOOTHING = 0.25          # EMA factor: higher = snappier, lower = smoother
SENSITIVITY_X = 7.0       # px of screen movement per degree of yaw
SENSITIVITY_Y = 9.0       # px of screen movement per degree of pitch
FLASH_DURATION = 0.08     # seconds the muzzle flash stays bright


def normalize_angle(a):
    """Wrap an angle to -180..180."""
    return ((a + 180) % 360) - 180


async def handler(websocket):
    with state_lock:
        state["connected"] = True
    print(f"[+] Phone connected: {websocket.remote_address}")
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
            except json.JSONDecodeError:
                continue

            msg_type = data.get("type")
            if msg_type == "orientation":
                with state_lock:
                    if state["yaw_ref"] is None:
                        state["yaw_ref"] = data.get("alpha", 0.0)
                    state["yaw"] = data.get("alpha", state["yaw"])
                    state["pitch"] = data.get("beta", state["pitch"])
                    state["roll"] = data.get("gamma", state["roll"])
            elif msg_type == "fire":
                with state_lock:
                    state["shots"] += 1
                    state["last_fire_time"] = time.time()
                    state["recoil"] = 1.0
                    shots = state["shots"]
                print(f"    FIRE #{shots}")
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        with state_lock:
            state["connected"] = False
            state["yaw_ref"] = None
        print("[-] Phone disconnected")


async def start_server():
    async with websockets.serve(handler, "0.0.0.0", PORT):
        print(f"WebSocket server listening on 0.0.0.0:{PORT}")
        await asyncio.Future()  # run forever


def run_server_in_thread():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(start_server())


def draw_crosshair(screen, cx, cy, color, r=18):
    pygame.draw.circle(screen, color, (cx, cy), r, 2)
    pygame.draw.line(screen, color, (cx - r - 12, cy), (cx - 5, cy), 2)
    pygame.draw.line(screen, color, (cx + 5, cy), (cx + r + 12, cy), 2)
    pygame.draw.line(screen, color, (cx, cy - r - 12), (cx, cy - 5), 2)
    pygame.draw.line(screen, color, (cx, cy + 5), (cx, cy + r + 12), 2)


def run_pygame():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Phone FPS Motion Demo")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 18)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        with state_lock:
            yaw = state["yaw"]
            pitch = state["pitch"]
            roll = state["roll"]
            connected = state["connected"]
            shots = state["shots"]
            last_fire_time = state["last_fire_time"]
            yaw_ref = state["yaw_ref"]

        # Aim relative to the yaw captured when the phone first connected,
        # so "pointing forward" maps to screen center instead of compass north.
        yaw_delta = normalize_angle(yaw - yaw_ref) if yaw_ref is not None else 0.0
        target_x = WIDTH / 2 + yaw_delta * SENSITIVITY_X
        target_y = HEIGHT / 2 + pitch * SENSITIVITY_Y
        target_x = max(20, min(WIDTH - 20, target_x))
        target_y = max(20, min(HEIGHT - 20, target_y))

        with state_lock:
            state["smoothed_x"] += (target_x - state["smoothed_x"]) * SMOOTHING
            state["smoothed_y"] += (target_y - state["smoothed_y"]) * SMOOTHING
            state["recoil"] *= 0.85
            recoil = state["recoil"]
            sx, sy = state["smoothed_x"], state["smoothed_y"]

        cx = int(sx)
        cy = int(sy - recoil * 30)

        flashing = (time.time() - last_fire_time) < FLASH_DURATION
        color = (255, 220, 80) if flashing else (240, 70, 70)

        screen.fill((14, 14, 18))

        status_color = (80, 220, 120) if connected else (220, 80, 80)
        status_text = "PHONE CONNECTED" if connected else "WAITING FOR PHONE..."
        screen.blit(font.render(status_text, True, status_color), (20, 16))
        screen.blit(
            font.render(f"yaw {yaw:6.1f}   pitch {pitch:6.1f}   roll {roll:6.1f}", True, (190, 190, 200)),
            (20, 42),
        )
        screen.blit(font.render(f"shots: {shots}", True, (190, 190, 200)), (20, 68))

        draw_crosshair(screen, cx, cy, color)
        if flashing:
            pygame.draw.circle(screen, (255, 240, 150), (cx, cy), 36, 4)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


def main():
    t = threading.Thread(target=run_server_in_thread, daemon=True)
    t.start()
    run_pygame()


if __name__ == "__main__":
    main()
