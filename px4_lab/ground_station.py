"""Status-only station for a single, dedicated Linux SITL test runner."""

import socket
import threading
import time

from pymavlink.dialects.v20 import common as mav


class GroundStation:
    """Announce the test station while monitoring autopilot status on the second link."""

    def __init__(self):
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.monitor, daemon=True)
        self.last_seen = 0.0
        self.error = None

    def start(self):
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=3)

    def connected(self):
        if self.error:
            raise RuntimeError("Test ground station stopped") from self.error
        return self.last_seen > 0 and time.monotonic() - self.last_seen < 4

    def monitor(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                udp.bind(("127.0.0.1", 14540))
                udp.settimeout(0.3)
                link = mav.MAVLink(None, srcSystem=255, srcComponent=190)
                link.robust_parsing = True
                due = 0.0
                while not self.stop.is_set():
                    try:
                        buf, addr = udp.recvfrom(65535)
                    except TimeoutError:
                        continue
                    if addr != ("127.0.0.1", 14580):
                        continue
                    for message in link.parse_buffer(buf) or []:
                        if (
                            message.get_srcSystem() != 1
                            or message.get_srcComponent() != 1
                        ):
                            continue
                        if (
                            message.get_type() == "HEARTBEAT"
                            and message.autopilot == mav.MAV_AUTOPILOT_PX4
                        ):
                            self.last_seen = time.monotonic()
                        elif message.get_type() == "STATUSTEXT":
                            print("SITL", message.text, flush=True)
                    if time.monotonic() >= due and self.last_seen:
                        beat = link.heartbeat_encode(
                            mav.MAV_TYPE_GCS,
                            mav.MAV_AUTOPILOT_INVALID,
                            0,
                            0,
                            mav.MAV_STATE_ACTIVE,
                        )
                        udp.sendto(beat.pack(link), addr)
                        link.seq = (link.seq + 1) % 256
                        due = time.monotonic() + 1
        except Exception as exc:
            self.error = exc
