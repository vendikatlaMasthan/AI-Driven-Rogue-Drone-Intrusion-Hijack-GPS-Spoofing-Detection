"""Lightweight geodesic helpers around Bengaluru (WGS-84 spherical approximation)."""

import math

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in metres between two lat/lon points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_M * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return initial bearing in degrees [0, 360) from point 1 to point 2."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dlambda = math.radians(lon2 - lon1)
    y = math.sin(dlambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def offset_latlon(lat: float, lon: float, north_m: float, east_m: float) -> tuple[float, float]:
    """Offset a lat/lon coordinate by local north/east displacements in metres."""
    dlat = math.degrees(north_m / EARTH_RADIUS_M)
    cos_lat = max(1e-6, math.cos(math.radians(lat)))
    dlon = math.degrees(east_m / (EARTH_RADIUS_M * cos_lat))
    return lat + dlat, lon + dlon


def delta_ne_m(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float]:
    """Return approximate (north_m, east_m) displacement from point 1 to point 2."""
    mid_lat = math.radians((lat1 + lat2) / 2.0)
    north_m = math.radians(lat2 - lat1) * EARTH_RADIUS_M
    east_m = math.radians(lon2 - lon1) * EARTH_RADIUS_M * math.cos(mid_lat)
    return north_m, east_m


def wrap_angle_diff_deg(target_deg: float, current_deg: float) -> float:
    """Return signed smallest angle delta (target - current) in [-180, 180]."""
    return (target_deg - current_deg + 180.0) % 360.0 - 180.0


def clamp(value: float, low: float, high: float) -> float:
    """Clamp a numeric value into [low, high]."""
    return max(low, min(high, value))
