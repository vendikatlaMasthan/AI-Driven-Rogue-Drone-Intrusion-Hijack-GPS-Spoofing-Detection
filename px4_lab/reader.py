"""Passive loopback receiver. Never sends commands or packets."""

import socket
import time
from dataclasses import dataclass
from math import degrees, isfinite

from pymavlink.dialects.v20 import common as mav


@dataclass(frozen=True)
class Observation:
    seconds: float
    lat: float
    lon: float
    msl_m: float
    north_mps: float
    east_mps: float
    heading_deg: float
    battery_pct: float | None
    relative_m: float
    landed: int | None

    def valid(self):
        return (
            all(isfinite(v) for v in vars(self).values() if v is not None)
            and abs(self.lat) <= 90
            and abs(self.lon) <= 180
            and 0 <= self.heading_deg < 360
            and (self.battery_pct is None or 0 <= self.battery_pct <= 100)
        )


class Stream:
    def __init__(self, port=14550):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", port))
        self.sock.settimeout(0.25)
        self.parser = mav.MAVLink(None)
        self.parser.robust_parsing = True
        self.cache = {}
        self.last = -2
        self.fix = None

    def read(self):
        try:
            data = self.sock.recv(65535)
        except TimeoutError:
            return
        for msg in self.parser.parse_buffer(data) or []:
            if msg.get_srcSystem() != 1 or msg.get_srcComponent() != 1:
                continue
            kind = msg.get_type()
            now = time.monotonic()
            if kind in (
                "GPS_RAW_INT",
                "LOCAL_POSITION_NED",
                "SYS_STATUS",
                "EXTENDED_SYS_STATE",
            ):
                self.cache[kind] = (now, msg)
            if kind != "GLOBAL_POSITION_INT" or msg.hdg >= 36000:
                continue

            def fresh(key, age, now=now):
                then, value = self.cache.get(key, (-100, None))
                return value if now - then < age else None

            gps = fresh("GPS_RAW_INT", 1.1)
            local = fresh("LOCAL_POSITION_NED", 0.5)
            status = fresh("SYS_STATUS", 5)
            state = fresh("EXTENDED_SYS_STATE", 3)
            if not gps or gps.fix_type < 3 or not local or not status:
                continue
            if abs(local.time_boot_ms - msg.time_boot_ms) > 500:
                continue
            t = msg.time_boot_ms / 1000
            if t - self.last < 2 or gps.time_usec == self.fix:
                continue
            obs = Observation(
                t,
                gps.lat / 1e7,
                gps.lon / 1e7,
                gps.alt / 1000,
                local.vx,
                local.vy,
                msg.hdg / 100,
                status.battery_remaining,
                msg.relative_alt / 1000,
                state.landed_state if state else None,
            )
            if obs.valid():
                self.last = t
                self.fix = gps.time_usec
                return obs

    def close(self):
        self.sock.close()


def ulog_rows(path):
    """Two-second causal samples. Never interpolate missing fixes or use future velocity."""
    from bisect import bisect_right

    from pyulog import ULog

    names = [
        "vehicle_gps_position",
        "vehicle_local_position",
        "battery_status",
        "vehicle_land_detected",
    ]
    u = ULog(str(path), names)
    topics = {d.name: d.data for d in u.data_list if d.multi_id == 0}
    gps, loc = (topics[k] for k in names[:2])
    prev = -2000000
    for i, stamp in enumerate(gps["timestamp"]):
        t = int(stamp)
        if t - prev < 2000000 or gps["fix_type"][i] < 3:
            continue
        j = bisect_right(loc["timestamp"], t) - 1
        if j < 0 or t - int(loc["timestamp"][j]) > 500000 or not loc["v_xy_valid"][j]:
            continue

        def latest(name, key, scale=1, t=t):
            if name not in topics:
                return None
            d = topics[name]
            k = bisect_right(d["timestamp"], t) - 1
            if k >= 0 and t - int(d["timestamp"][k]) <= 5000000:
                return float(d[key][k]) * scale

        landed = latest("vehicle_land_detected", "landed")
        row = Observation(
            t / 1e6,
            float(gps["latitude_deg"][i]),
            float(gps["longitude_deg"][i]),
            float(gps["altitude_msl_m"][i]),
            float(loc["vx"][j]),
            float(loc["vy"][j]),
            degrees(loc["heading"][j]) % 360,
            latest("battery_status", "remaining", 100),
            -float(loc["z"][j]),
            None if landed is None else (1 if landed else 2),
        )
        if row.valid():
            yield row
            prev = t
