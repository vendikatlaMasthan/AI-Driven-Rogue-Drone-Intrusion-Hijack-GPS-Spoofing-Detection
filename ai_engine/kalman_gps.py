"""Isotropic position Kalman filter in a local north/east frame with IMU control."""

from math import hypot, log, sqrt

R = 1.4**2


def chi2_limit(alpha):
    # Exact upper-tail quantile for two independent Gaussian innovations.
    return -2 * log(alpha)


class Kalman:
    def __init__(self):
        self.offset = (0.0, 0.0)  # posterior position relative to last GPS fix
        self.variance = R

    def step(self, error, dt):
        prior = self.variance + (0.25 * dt) ** 2
        s = prior + R
        innovation = tuple(e - o for e, o in zip(error, self.offset))
        gain = prior / s
        self.offset = tuple((gain - 1) * x for x in innovation)
        self.variance = (1 - gain) * prior
        distance = hypot(*innovation)
        return (
            distance,
            distance**2 / s,
            sqrt(s),
            tuple(x / sqrt(s) for x in innovation),
        )
