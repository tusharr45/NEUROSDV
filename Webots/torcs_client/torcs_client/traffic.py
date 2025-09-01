import socket
import threading
import time
from typing import List, Dict

# ---------------------------
# Robust parser (no crash on weird tokens)
# ---------------------------
def parse_state(msg: str) -> Dict:
    state: Dict = {}
    if not msg:
        return state
    msg = msg.strip()
    if not msg.startswith("(") or ")" not in msg:
        return state
    # remove outer parens and split on ")("
    chunks = msg.strip("()").split(")(")
    for item in chunks:
        if not item:
            continue
        # split key and value(s)
        key, sep, rest = item.partition(" ")
        if not sep:
            # keys with no value (ignore)
            continue
        if key in ("track", "opponents"):
            vals = []
            for t in rest.split():
                try:
                    vals.append(float(t))
                except ValueError:
                    pass
            state[key] = vals
        else:
            try:
                state[key] = float(rest)
            except ValueError:
                state[key] = rest
    return state


def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


# ---------------------------
# Core UDP client
# ---------------------------
class SCRTrafficClient(threading.Thread):
    """
    Runs one traffic car on a given UDP port.
    """
    def init(self, port: int, name: str, target_kmh: float):
        super().init(daemon=True)
        self.port = port
        self.name = name
        self.target_kmh = target_kmh
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.server = ("127.0.0.1", port)
        self.sock.settimeout(1.0)
        self._running = True

        # steering smoothing
        self.last_steer = 0.0

    def stop(self):
        self._running = False

    def init(self):
        # Basic init; TORCS will bind each SCR bot to a different port (3001, 3002, ...)
        # Your main car uses 3001; traffic cars will use 3002+.
        init_msg = f"SCR(init{self.name})"
        self.sock.sendto(init_msg.encode("utf-8"), self.server)

    def drive_logic(self, s: Dict) -> Dict:
        """
        Very simple 'traffic' logic:
        - Center in lane using track sensors
        - Hard cap speed to target_kmh
        - Slow/stop when an opponent is close ahead
        """
        speed = float(s.get("speedX", 0.0))              # km/h in TORCS SCR
        track = s.get("track", [200.0] * 19)
        opponents = s.get("opponents", [200.0] * 36)

        # --- Lane centering from track sensors ---
        # use small offset between mid-left and mid-right to decide turn
        mid_left = track[7] if len(track) > 7 else 200.0
        mid_right = track[11] if len(track) > 11 else 200.0
        diff = mid_left - mid_right

        steer = clip(diff * 0.01, -0.3, 0.3)  # small gentle steering
        # smooth
        steer = 0.7 * self.last_steer + 0.3 * steer
        self.last_steer = steer

        # --- Speed target ---
        target = self.target_kmh  # hard desired cruise speed (km/h)

        # Slow down if something is close in front sector (indices ~16..20 face forward)
        front_sector = opponents[16:20] if len(opponents) >= 20 else [200.0]
        gap_ahead = min(front_sector)
        if gap_ahead < 25:  # meters
            target = min(target, 10.0)   # creep
        if gap_ahead < 12:
            target = 0.0                 # stop

        # --- Accel / Brake based on target vs current speed ---
        if speed < target - 2:
            accel, brake = 0.18, 0.0   # gentle throttle
        elif speed > target + 1:
            accel, brake = 0.0, 0.6    # apply brake
        else:
            accel, brake = 0.05, 0.0   # tiny maintenance

        # --- Super conservative gear logic (always >= 2) ---
        gear = int(s.get("gear", 2))
        if gear <= 0:
            gear = 2
        if speed < 15 and gear > 2:
            gear = 2
        elif speed > 35 and gear < 3:
            gear = 3

        return {"steer": steer, "accel": accel, "brake": brake, "gear": gear}
def run(self):
        self.init()
        print(f"[Traffic] {self.name} waiting for server on UDP {self.port}...")
        while self._running:
            try:
                data, _ = self.sock.recvfrom(16384)
            except socket.timeout:
                # keep sending idle commands so TORCS doesn't drop us
                idle = "(accel 0)(brake 0)(steer 0)(gear 2)"
                self.sock.sendto(idle.encode("utf-8"), self.server)
                continue

            msg = data.decode("utf-8", errors="ignore")
            state = parse_state(msg)

            act = self.drive_logic(state)
            cmd = f"(accel {act['accel']})(brake {act['brake']})(steer {act['steer']})(gear {act['gear']})"
            self.sock.sendto(cmd.encode("utf-8"), self.server)


# ---------------------------
# Launch a fleet of traffic cars
# ---------------------------
def main():
    """
    Run this script in a separate terminal.
    Keep your own car script unchanged (it should use port 3001).
    In TORCS 'Quick Race', add as many SCR drivers as you have ports here.
    """
    # Configure your traffic fleet here (port, name, cruise speed in km/h)
    fleet_cfg = [
        (3002, "SlowCar_20", 20.0),
        (3003, "SlowCar_25", 25.0),
        (3004, "Van_30",     30.0),
        (3005, "Truck_18",   18.0),
    ]

    bots: List[SCRTrafficClient] = []
    for port, name, spd in fleet_cfg:
        bot = SCRTrafficClient(port=port, name=name, target_kmh=spd)
        bot.start()
        bots.append(bot)

    print("[Traffic] Fleet started:", ", ".join(f"{b.name}@{b.port}" for b in bots))
    print("[Traffic] Make sure TORCS has the same number of SCR cars and ports 3002.. up are open.")
    print("[Traffic] Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        for b in bots:
            b.stop()
        print("\n[Traffic] Stopped.")

if __name__ == "__main__":
    main()