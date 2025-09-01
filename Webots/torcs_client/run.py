import socket

# extra socket for voice assistant
voice_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
voice_addr = ("127.0.0.1", 6000)  # voice_runner will listen here

import math
import time

# ---------------------------
# Globals
# ---------------------------
last_steer = 0.0
last_target_speed = 0.0

def parse(msg: str):
    state = {}
    msg = msg.strip()
    if not msg:
        return state
    parts = msg.strip("()").split(")(")
    for item in parts:
        if " " not in item:
            continue
        key, val = item.split(" ", 1)
        if key in ("track", "opponents"):
            try:
                state[key] = [float(v) for v in val.split()]
            except:
                state[key] = []
        else:
            try:
                state[key] = float(val)
            except:
                state[key] = val
    return state

def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

def drive(state):
    global last_steer, last_target_speed

    speed = state.get("speedX", 0.0)
    track = state.get("track", [200]*19)

    # --- Sensors ---
    front = track[9]
    left = track[5]
    right = track[13]
    mid_left = track[7]
    mid_right = track[11]

    # --- Steering control (centre line following) ---
    error_near = (mid_left - mid_right) / max(front, 1.0)
    error_far = (track[2] - track[16]) / max(front + 40.0, 1.0)
    error = 0.3 * error_near + 0.7 * error_far

    kp, kd = 0.8, 0.2
    steer_raw = kp * error - kd * (error - last_steer)

    alpha = 0.6
    steer = alpha * last_steer + (1 - alpha) * steer_raw
    steer = clip(steer, -1, 1)
    last_steer = steer

    # --- Speed control ---
    base_speed = 250
    new_target_speed = base_speed / (1.0 + abs(steer) * 3.0)

    # Curve slowdown
    if front < 80:
        new_target_speed = min(new_target_speed, 110)   # sharp curve → 110
    elif front < 120:
        new_target_speed = min(new_target_speed, 150)   # medium curve → 150

    # Straight road → always max speed
    if abs(steer) < 0.05 and front > 120:
        new_target_speed = base_speed

    # Smooth transition
    target_speed = 0.7 * last_target_speed + 0.3 * new_target_speed
    last_target_speed = target_speed

    # --- Accel / Brake ---
    if speed < target_speed - 5:
        accel, brake = 1.0, 0.0
    elif speed > target_speed + 5:
        accel, brake = 0.0, 0.8
    else:
        accel, brake = 0.3, 0.0

    # --- Gear shifting ---
    gear = int(state.get("gear", 1))
    if gear <= 0: gear = 1
    if speed > 40 and gear < 2: gear = 2
    if speed > 80 and gear < 3: gear = 3
    if speed > 120 and gear < 4: gear = 4
    if speed > 160 and gear < 5: gear = 5
    if speed > 200 and gear < 6: gear = 6

    return {"steer": steer, "accel": accel, "brake": brake, "gear": gear}

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server = ("127.0.0.1", 3001)
    sock.settimeout(1.0)

    sock.sendto("SCR(init 1)".encode(), server)
    print("[Client] Init sent → waiting for server data...")

    while True:
        try:
            data, _ = sock.recvfrom(10000)
            msg = data.decode("utf-8", errors="ignore")
            state = parse(msg)
            action = drive(state)
            cmd = (
                f"(accel {action['accel']})"
                f"(brake {action['brake']})"
                f"(steer {action['steer']})"
                f"(gear {action['gear']})"
            )
            log_line = f"SPEED={state.get('speedX',0):.1f} STEER={action['steer']:.2f}"
            # send telemetry to voice assistant
            # print to console (for you)
            print(log_line, flush=True)
            voice_sock.sendto(log_line.encode(), voice_addr)
            # also write to telemetry.log (for voice assistant)
            with open("telemetry.log", "a") as f:
                f.write(log_line + "\n")
                
            sock.sendto(cmd.encode(), server)
        except socket.timeout:
            print("[Client] No data...")
            continue
        except KeyboardInterrupt:
            break

if __name__ == "__main__":
    main()
