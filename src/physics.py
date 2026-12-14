"""Scalar KSP diagnostics in SI. None means insufficient inputs."""
import math

G0 = 9.80665


def valid(*values):
    return all(type(x) in (float, int) and math.isfinite(x) for x in values)


def acceleration(thrust, mass):
    if valid(thrust, mass) and thrust >= 0 and mass > 0:
        return thrust / mass


def twr(thrust, mass, gravity):
    a = acceleration(thrust, mass)
    if valid(a, gravity) and gravity > 0:
        return a / gravity


def circular(mu, radius):
    if valid(mu, radius) and mu > 0 and radius > 0:
        return math.sqrt(mu / radius)


def escape(mu, radius):
    speed = circular(mu, radius)
    if speed is not None:
        return math.sqrt(2) * speed


def dynamic_pressure(density, speed):
    if valid(density, speed) and min(density, speed) >= 0:
        return density * speed**2 / 2


def flow(thrust, isp):
    if valid(thrust, isp) and thrust >= 0 and isp > 0:
        return thrust / (G0 * isp)


def delta_v(start, end, isp):
    if valid(start, end, isp) and start >= end > 0 and isp > 0:
        return isp * G0 * math.log(start / end)


def energy(mu, radius, speed):
    if valid(mu, radius, speed) and mu > 0 and radius > 0 and speed >= 0:
        return speed**2 / 2 - mu / radius


def tangential(omega, radius, latitude):
    if valid(omega, radius, latitude) and radius > 0 and abs(latitude) <= math.pi / 2:
        return abs(omega) * radius * math.cos(latitude)


def local(vector, lat, lon, inverse=False):
    """Body-fixed components to up/north/east. Transpose for inverse."""
    a, b = math.sin(lat), math.cos(lat)
    c, d = math.cos(lon), math.sin(lon)
    basis = ((b*c, a, b*d), (-a*c, b, -a*d), (-d, 0, c))
    return tuple(math.sumprod(axis, vector) for axis in (zip(*basis) if inverse else basis))
