"""Read-only snapshot primitives. Keys keep their API names for traceability."""
from contextvars import ContextVar
from enum import Enum
import math
import re
import krpc

from . import physics as p


checkpoint = ContextVar("inspection_checkpoint", default=lambda: None)


issues = ContextVar("inspection_issues", default=None)
location = ContextVar("inspection_location", default="inspeção")


def diagnostic(exc, call):
    # Never expose server stack traces, paths or arbitrary exception text.
    first = str(exc).partition("\n")[0].strip()
    message = first if re.fullmatch(r"[\w .(),-]{1,160}", first) else "Mensagem omitida"
    return dict(component=location.get(), call=call, error=type(exc).__name__, message=message)


def read(obj, key, *args):
    checkpoint.get()()
    try:
        value = getattr(obj, key)
        value = value(*args) if callable(value) else value
        return value.name if isinstance(value, Enum) else value
    except (krpc.error.ConnectionError, ConnectionError, TimeoutError, InterruptedError):
        raise
    except Exception as exc:
        # kRPC can generate exception classes per connection (not RemoteError subclasses).
        if not (isinstance(exc, (AttributeError, ValueError, TypeError, krpc.error.RemoteError))
                or getattr(type(exc), "_service_name", None)
                or type(exc).__module__.startswith("krpc.")):
            raise
        errors = issues.get()
        if errors is not None and obj is not None and not isinstance(exc, AttributeError):
            errors.append(diagnostic(exc, type(obj).__name__ + "." + key))
        return None


def oid(obj):
    return krpc.get_object_id(obj) if obj is not None else None


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (tuple, list)):
        return [clean(v) for v in x]
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x if isinstance(x, (str, int, float, bool)) else None


def datum(value, unit="1", source="kRPC", quality="direto"):
    value = clean(value)
    if value is None or (isinstance(value, list) and None in value):
        quality = "indisponível"
    return dict(value=value, unit=unit, source=source, quality=quality)


def fields(obj, spec):
    result = {}
    for item in spec.split():
        key, _, unit = item.partition(":")
        result[key] = datum(read(obj, key), unit or "1")
    return result


def calc(x, unit, formula, estimate=False):
    return datum(x, unit, formula, "estimado" if estimate else "calculado")


def atmosphere(body, height, lat, lon):
    # SI inside; kRPC position_at_altitude expects degrees.
    frame = read(body, "reference_frame")
    pos = read(body, "position_at_altitude", math.degrees(lat), math.degrees(lon), height, frame) if frame is not None else None
    return dict(altitude=datum(height, "m", "ASL"), latitude=datum(lat, "rad", "consulta"),
                longitude=datum(lon, "rad", "consulta"),
                pressure_at=datum(read(body, "pressure_at", height), "Pa"),
                density_at=datum(read(body, "density_at", height), "kg/m³", "kRPC · altitude", "estimado"),
                atmospheric_density_at_position=datum(read(body, "atmospheric_density_at_position", pos, frame) if pos is not None else None, "kg/m³"),
                temperature_at=datum(read(body, "temperature_at", pos, frame) if pos is not None else None, "K"))


def planet(body, height, lat, lon, divisions=4):
    data = fields(body, """name is_star mass:kg equatorial_radius:m gravitational_parameter:m³/s²
        surface_gravity:m/s² rotational_period:s rotational_speed:rad/s rotation_angle:rad
        has_atmosphere atmosphere_depth:m has_atmospheric_oxygen sphere_of_influence:m
        has_solid_surface has_ocean""")
    frame = read(body, "non_rotating_reference_frame")
    orbit = read(body, "orbit")
    satellites = read(body, "satellites")
    data.update(parent=datum(read(read(orbit, "body"), "name"), source="kRPC · orbit.body"),
                satellites=datum([read(b, "name") for b in satellites] if satellites is not None else None),
                angular_velocity=datum(read(body, "angular_velocity", frame) if frame is not None else None, "rad/s", "kRPC · não rotativo"))
    radius, mu = data["equatorial_radius"]["value"], data["gravitational_parameter"]["value"]
    data.update(escape=calc(p.escape(mu, radius), "m/s", "√(2μ/R)"),
                circular=calc(p.circular(mu, radius), "m/s", "√(μ/R) · superfície ideal"),
                tangential=calc(p.tangential(data["rotational_speed"]["value"], radius, lat), "m/s", "|ω|R cos φ"))
    profile = []
    if data["has_atmosphere"]["value"]:
        top = data["atmosphere_depth"]["value"]
        levels = {0, height}
        if top and top > 0:
            levels.update(top*i/divisions for i in range(1, divisions+1))
        profile = [atmosphere(body, h, lat, lon) for h in sorted(levels)]
    return dict(physical=data, orbit=fields(orbit, """semi_major_axis:m eccentricity inclination:rad
                longitude_of_ascending_node:rad argument_of_periapsis:rad mean_anomaly_at_epoch:rad epoch:s period:s"""),
                profile=profile)
