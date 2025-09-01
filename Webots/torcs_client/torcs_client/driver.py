import socket
import struct

class TORCSClient:
    def init(self, host='127.0.0.1', port=3001):
        self.host = host
        self.port = port
        self.sock = None

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        print(f"[TORCSClient] Connecting to {self.host}:{self.port}...")
        self.sock.connect((self.host, self.port))
        print("[TORCSClient] Connected.")

    def get_sensors(self):
        # Expect 27 doubles (simplified assumption)
        data = self.sock.recv(27 * 8)
        if len(data) < 8:
            return None
        speed_x = struct.unpack('!d', data[:8])[0]
        return {'speed_x': speed_x}

    def send_controls(self, steer, accel, brake):
        msg = struct.pack('!ff', steer, accel) + struct.pack('!d', brake)
        self.sock.sendall(msg)

    def disconnect(self):
        if self.sock:
            self.sock.close()
            print("[TORCSClient] Disconnected.")