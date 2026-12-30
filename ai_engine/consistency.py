from math import atan2, degrees, hypot
from drone_simulator.geo import wrap_angle_diff_deg


def compare(packet, displacement, velocity_error, dt, previous):
    gps_velocity = tuple(x / dt for x in displacement)
    heading = degrees(atan2(gps_velocity[1], gps_velocity[0]))
    compass = packet.get("compass_deg")
    baro = packet.get("baro_alt_m")
    angle = (
        abs(wrap_angle_diff_deg(heading, compass))
        if compass is not None and hypot(*gps_velocity) > 3
        else 0.0
    )
    altitude = (
        abs(packet["gps"]["alt_m"] - baro)
        if baro is not None and "alt_m" in packet["gps"]
        else 0.0
    )
    v, a = previous
    acc = tuple((x - y) / dt for x, y in zip(gps_velocity, v)) if v else None
    jerk = hypot(*[x - y for x, y in zip(acc, a)]) / dt if acc and a else 0.0
    accel = hypot(*acc) if acc else 0.0
    flags = []
    if altitude > 7:
        flags.append("altitude")
    if hypot(*displacement) < 0.01 and velocity_error > 3:
        flags.append("freeze")
    if velocity_error > 9 and angle > 70:
        flags.append("heading")
    if velocity_error > 10 and (accel > 16 or jerk > 18):
        flags.append("dynamics")
    return (
        (gps_velocity, acc),
        dict(
            velocity_error=velocity_error,
            heading_error=angle,
            altitude_error=altitude,
            acceleration=accel,
            jerk=jerk,
        ),
        flags,
    )
