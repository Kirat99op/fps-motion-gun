# Phone Motion Gun — Prototype

Turns your iPhone into a motion-tracked aim controller. Rotation (yaw/pitch/roll)
is accurate and driftless enough for aiming — real position tracking is NOT
attempted here, since a phone's accelerometer alone drifts within seconds
(this is true of any IMU-only device, not just the iPhone).

## What's in this folder
- `index.html` — the page you open on your iPhone. Reads motion sensors, sends them over WebSocket, has a fire trigger zone.
- `server.py` — runs on your PC. Receives the phone's data and renders a crosshair that moves with your aim, with muzzle flash + shot counter.
- `https_server.py` — serves `index.html` over HTTPS (iOS requires this to grant sensor permission).

## Setup (one time)

1. Make sure your PC and iPhone are on the **same Wi-Fi network**.
2. Install dependencies on your PC:
   ```
   pip install websockets pygame
   ```
3. Generate a local self-signed HTTPS certificate (only needed once):
   ```
   openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=localhost"
   ```
   (On Windows, use Git Bash or WSL if `openssl` isn't found directly — you have both environments already.)

## Running it

1. Find your PC's local IP address:
   - Windows: `ipconfig` → look for IPv4 Address
   - Mac: `ipconfig getifaddr en0`
2. Start the aim server:
   ```
   python server.py
   ```
   A pygame window opens saying "WAITING FOR PHONE...".
3. In a second terminal, start the HTTPS page server:
   ```
   python https_server.py
   ```
4. On your iPhone, open Safari and go to:
   ```
   https://<PC-IP>:8443
   ```
   Safari will warn the certificate isn't trusted — tap **Show Details → visit this website**. This is expected for a local dev cert.
5. Tap **Enable Motion Sensors** and allow the permission prompt.
6. In the IP field, type your PC's IP and the server port, e.g. `192.168.1.42:8765`, then tap **Connect**.
7. Hold the phone like a gun and move it — the crosshair in the pygame window should track your aim. Hold your thumb on the bottom zone and tap to fire.

## Tuning
In `server.py`:
- `SENSITIVITY_X` / `SENSITIVITY_Y` — how far the reticle moves per degree of rotation.
- `SMOOTHING` — higher = snappier/more raw, lower = smoother but laggier.
- Yaw is zeroed to whatever direction you're facing when the phone first connects, so "pointing forward" = screen center rather than magnetic north.

## Where to go from here
- Add a physical trigger button wired to an Arduino Nano over serial instead of a touch zone (you've already got the Arduino serial pattern from your buzzer project) — more tactile than tapping glass.
- Swap the pygame reticle for an actual target-shooting mini-game (spawn random circles, score hits) since you already have shot events coming through.
- If you ever want this to feel more like VR aiming, use `gamma`/`roll` too, for weapon tilt/lean instead of just yaw/pitch.
