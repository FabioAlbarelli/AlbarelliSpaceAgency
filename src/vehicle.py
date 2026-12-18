"""Passively characterize the current KSP configuration."""
import math
from .actuation import modulation
from .planetary import calc, datum, fields, oid, read, location
from . import physics as p


def engine(obj):
    info = fields(obj, """active propellant_names propellant_ratios thrust:N max_thrust:N
        available_thrust:N specific_impulse:s vacuum_specific_impulse:s throttle throttle_locked
        independent_throttle thrust_limit can_shutdown can_restart gimballed has_fuel flameout""")
    fixed = info["gimballed"]["value"] is False
    if info["gimballed"]["value"] is not True:
        for key in ("gimbal_limit", "gimbal_locked"):
            info[key] = datum(None, source="motor sem gimbal" if fixed else "gimbal não confirmado")
    else:
        info.update(fields(obj, "gimbal_limit gimbal_locked"))
    names = info["propellant_names"]["value"]
    angle = None if fixed else read(obj, "gimbal_range")
    info.update(gimbal_range=calc(math.radians(angle) if p.valid(angle) else None, "rad", "kRPC · ° × π/180"),
                modulation=calc(modulation(names, info["independent_throttle"]["value"],
                                             info["throttle_locked"]["value"]), "1", "propelentes e flags", True),
                propulsion=calc(("sólida" if "SolidFuel" in names else "líquida" if "LiquidFuel" in names
                                else "elétrica" if "XenonGas" in names else None) if names else None,
                                "1", "propelentes", True),
                flow=calc(p.flow(info["thrust"]["value"], info["specific_impulse"]["value"]),
                          "kg/s", "F/(g₀ Isp)", True))
    return info


def component(part, frame):
    data = fields(part, "name")
    location.set(f"{location.get()} · {data['name']['value'] or 'N/D'}")
    data.update(fields(part, """title stage decouple_stage mass:kg dry_mass:kg temperature:K
                  max_temperature:K skin_temperature:K max_skin_temperature:K crossfeed"""))
    modules = read(part, "modules")
    names = [read(m, "name") for m in modules] if modules is not None else None
    data.update(id=datum(oid(part)), parent=datum(oid(read(part, "parent"))),
                modules=datum(names), rotation=datum(read(part, "rotation", frame) if frame is not None else None,
                                                    source="kRPC · veículo xyzw"))
    resources = read(read(part, "resources"), "all")
    stock = []
    for resource in resources or []:
        name, amount, density = (read(resource, k) for k in ("name", "amount", "density"))
        stock.append(dict(name=datum(name), amount=datum(amount, "unid. KSP"),
                          mass=calc(amount*density if p.valid(amount, density) else None,
                                    "kg", "quantidade × densidade kRPC")))
    data["resources_known"] = datum(resources is not None, source="consulta")
    tags = []
    for key in ("reaction_wheel", "control_surface", "rcs", "leg", "wheel", "solar_panel", "decoupler"):
        if read(part, key) is not None:
            tags.append(key)
    for name in names or []:
        if name and any(token in name.lower() for token in
                        ("ablator", "generator", "alternator", "separate", "decouple", "landing", "parachute", "fuelcell")):
            tags.append(name)
    motor, chute = read(part, "engine"), read(part, "parachute")
    if motor is not None:
        tags.append("engine")
    recovery = {}
    if chute is not None:
        tags.append("parachute")
        recovery = fields(chute, "state armed deployed deploy_altitude:m safe_state")
        atm = read(chute, "deploy_min_pressure")
        recovery["deploy_min_pressure"] = calc(atm*101325 if p.valid(atm) else None, "Pa", "atm × 101325")
    if any("ablator" in n.lower() for n in tags) or any(r["name"]["value"] == "Ablator" for r in stock):
        tags.append("escudo térmico provável")
        data["protected_normal"] = datum(None, source="normal térmica não confirmada")
    data["systems"] = calc(tags or None, "1", "tipos, módulos e recursos reconhecidos", True)
    return dict(part=data, resources=stock, engine=engine(motor) if motor is not None else None, recovery=recovery)


def stages(vessel, ready):
    result = {}
    for key in ("stages", "decouple_stages"):
        location.set("veículo")
        groups = read(vessel, key)
        records = []
        for index, group in enumerate(groups or []):
            location.set(f"{key}[{index}]")
            parts = read(group, "parts")
            entry = dict(number=datum(read(group, "number")),
                         parts=datum([oid(part) for part in parts] if parts is not None else None))
            if key == "stages":
                values = [read(group, k) if ready else None for k in ("start_mass", "end_mass", "specific_impulse")]
                entry.update(start_mass=datum(values[0], "kg", "kRPC · previsão", "estimado"),
                             end_mass=datum(values[1], "kg", "kRPC · previsão", "estimado"),
                             specific_impulse=datum(values[2], "s", "kRPC · previsão", "estimado"),
                             ideal_delta_v=calc(p.delta_v(*values), "m/s", "g₀ Isp ln(m₀/m₁)", True))
            records.append(entry)
        result[key] = records if groups is not None else None
    return result


def vehicle(vessel, body):
    data = fields(vessel, """name situation mass:kg dry_mass:kg thrust:N max_thrust:N available_thrust:N
        crew_count crew_capacity moment_of_inertia:kg·m² available_torque:N·m delta_v_ready""")
    data.update(fields(read(vessel, "control"), "current_stage state sas rcs"))
    frame = read(vessel, "reference_frame")
    fixed = read(body, "reference_frame")
    inertial = read(body, "non_rotating_reference_frame")
    data.update(id=datum(oid(vessel)), body=datum(read(body, "name")),
                center_of_mass=datum(read(vessel, "position", fixed) if fixed is not None else None, "m", "kRPC · corpo rotativo"),
                angular_velocity=datum(read(vessel, "angular_velocity", inertial) if inertial is not None else None, "rad/s", "kRPC · não rotativo"),
                bounding_box=datum(read(vessel, "bounding_box", frame) if frame is not None else None, "m", "kRPC · veículo"))
    flight = read(vessel, "flight", fixed) if fixed is not None else None
    data.update(fields(flight, "mean_altitude:m speed_of_sound:m/s true_air_speed:m/s atmosphere_density:kg/m³"))
    parts = read(read(vessel, "parts"), "all")
    items = []
    for index, part in enumerate(parts or []):
        token = location.set(f"peça {index+1}")
        try:
            items.append(component(part, frame))
        finally:
            location.reset(token)
    data["part_count"] = datum(len(parts) if parts is not None else None)
    motors = [i["engine"] for i in items if i["engine"]]
    fuels = [m["propellant_names"]["value"] for m in motors]
    prop_mass = None
    if (motors and all(fuels) and all(i["part"]["resources_known"]["value"] for i in items)
            and all(r["name"]["value"] for i in items for r in i["resources"])):
        names = set().union(*fuels)
        amounts = [r["mass"]["value"] for i in items for r in i["resources"] if r["name"]["value"] in names]
        if amounts and p.valid(*amounts):
            prop_mass = sum(amounts)
    get = lambda k: data[k]["value"]
    radius, mu, alt = read(body, "equatorial_radius"), read(body, "gravitational_parameter"), get("mean_altitude")
    r = radius+alt if p.valid(radius, alt) else None
    g = mu/r**2 if p.valid(mu, r) and r > 0 and mu > 0 else None
    velocity = read(vessel, "velocity", inertial) if inertial is not None else None
    speed = math.hypot(*velocity) if velocity and p.valid(*velocity) else None
    installed = [m["available_thrust"]["value"] for m in motors]
    capacity = sum(installed) if installed and p.valid(*installed) else None
    data.update(installed_twr=calc(p.twr(capacity, get("mass"), g), "1", "Σ F disponível / mg · sem sequência", True),
                propellant_mass=calc(prop_mass, "kg", "estoque de propelentes reconhecidos", True),
                gravity=calc(g, "m/s²", "μ/r²"),
                twr=calc(p.twr(get("thrust"), get("mass"), g), "1", "F/mg"),
                potential_twr=calc(p.twr(get("max_thrust"), get("mass"), g), "1", "max_thrust/mg", True),
                propulsion_acceleration=calc(p.acceleration(get("thrust"), get("mass")), "m/s²", "F/m"),
                dynamic_pressure=calc(p.dynamic_pressure(get("atmosphere_density"), get("true_air_speed")), "Pa", "ρv²/2"),
                specific_energy=calc(p.energy(mu, r, speed), "J/kg", "v²/2 − μ/r"))
    return dict(summary=data, components=items, **stages(vessel, get("delta_v_ready")))
