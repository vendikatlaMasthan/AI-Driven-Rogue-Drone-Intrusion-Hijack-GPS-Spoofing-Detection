"""One causal extractor per drone. Inputs are measured positions, sensors and time only."""

from datetime import datetime
from math import hypot
from drone_simulator.geo import delta_ne_m
from .kalman_gps import Kalman
from .cusum import Cusum
from .consistency import compare

NAMES = [
    "residual",
    "nis",
    "cusum",
    "velocity_error",
    "heading_error",
    "altitude_error",
    "acceleration",
    "jerk",
]


class Features:
    def __init__(self, k):
        self.filter = Kalman()
        self.cusum = Cusum(k)
        self.last = None
        self.previous = (None, None)

    def step(self, p):
        self.reanchored = False
        t = datetime.fromisoformat(p["timestamp"].replace("Z", "+00:00")).timestamp()
        pos = (p["gps"]["lat"], p["gps"]["lon"])
        vel = (p["imu"]["vel_north"], p["imu"]["vel_east"])
        if self.last is None or t - self.last[0] > 30:
            self.__init__(self.cusum.k)
            self.reanchored = True
            self.last = (t, pos, vel)
            return None
        old, origin, v = self.last
        dt = t - old
        if dt <= 0:
            return None
        self.last = (t, pos, vel)
        d = delta_ne_m(*origin, *pos)
        error = tuple(x - 0.5 * (a + b) * dt for x, a, b in zip(d, v, vel))
        residual, nis, sigma, z = self.filter.step(error, dt)
        self.previous, checks, flags = compare(
            p, d, hypot(*error) / dt, dt, self.previous
        )
        return dict(
            residual=residual,
            nis=nis,
            sigma=sigma,
            cusum=self.cusum.step(z),
            z=z,
            flags=flags,
            **checks,
        )
