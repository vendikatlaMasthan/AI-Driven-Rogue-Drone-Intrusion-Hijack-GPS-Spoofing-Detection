"""Two-sided cumulative sums for both standardised innovation components."""


class Cusum:
    def __init__(self, k):
        self.k = k
        self.sums = [0.0] * 4

    def step(self, z):
        self.sums = [
            max(0.0, v + x - self.k) for v, x in zip(self.sums, (*z, -z[0], -z[1]))
        ]
        return max(self.sums)
