"""Offline planar benchmark for Explorer III, with scripted operator staging."""
from math import cos, exp, hypot, radians, sin
from types import SimpleNamespace

from src.dynamics import orbital
from src.guidance import Guidance, basis
from src.readiness import EXPLORER_III
from src.physics import G0


def simulate(config=None, drag=.45, response=1.):
    guide = Guidance(config)
    world = SimpleNamespace(mu=3.5316e12, radius=600000., top=70000.)
    omega = .0002915709
    dt = .2
    pitch, rate, height, vertical = 90., 0., 76., .1
    east = omega*(world.radius+height)
    fuel, mass, power = 10000., 15470., 1.
    engine = EXPLORER_III[0]
    trace = []
    for i in range(1500):
        radius = world.radius+height
        horizontal = east-omega*radius
        speed = hypot(vertical, horizontal)
        density = exp(-height/6000) if height < world.top else 0
        q = .5*1.15*density*speed**2
        isp = engine.isp_vac+(engine.isp_sea-engine.isp_vac)*density
        available = engine.thrust_vac*isp/engine.isp_vac
        orbit = orbital(world, (radius, 0., 0., vertical, 0., east))
        f, r = basis(pitch, 90., 90.)
        row = dict(ut=10+i*dt, met=i*dt, situation="flying", current_stage=engine.stage,
                   vessel="ASA Explorer III", revision="Rev. 01", body="Kerbin",
                   latitude=0., longitude=0., vertical_speed=vertical, horizontal_speed=abs(horizontal),
                   mean_altitude=height, dynamic_pressure=q, mass=mass, speed=speed, pitch=pitch,
                   apoapsis_altitude=orbit["apoapsis"], periapsis_altitude=orbit["periapsis"],
                   forward_local=f, right_local=r, angular_velocity=[0., rate, 0.],
                   available_thrust=available, thrust=available*power, throttle=power,
                   control_inputs={"sas":False}, resources=dict(ElectricCharge=50,
                   LiquidFuel=.45*fuel/5, Oxidizer=.55*fuel/5))
        plan = guide.step(row)
        trace.append((row, plan))
        if i and (plan["block"] or plan["phase"] == "CUTOFF"):
            break
        if i:
            power = plan["power"]
        if power is None:
            break
        thrust = power*available
        burn = min(fuel-(4000 if engine.stage == 4 else 0), dt*thrust/(G0*isp))
        force = burn*G0*isp/dt
        dv = (force*sin(radians(pitch))-drag*q*vertical/speed)/mass
        de = (force*cos(radians(pitch))-drag*q*horizontal/speed)/mass
        vertical += dt*(dv-world.mu/radius**2+east**2/radius)
        east += dt*(de-vertical*east/radius)
        height += vertical*dt
        mass -= burn
        fuel -= burn
        # Damped angular dynamics. Positive yaw turns east with this initial roll.
        torque = response*(.45 if engine.stage == 4 else 2.)
        rate += dt*(-torque*plan["axes"]["yaw"]-.65*rate)
        pitch += dt*rate*180/3.141592653589793
        if engine.stage == 4 and fuel <= 4000:
            mass -= engine.discard
            engine = EXPLORER_III[1]
            rate += .03
            power = 1.
    return trace


if __name__ == "__main__":
    for drag, response in ((.45,1.), (.65,.75), (.3,1.25)):
        trace = simulate(drag=drag, response=response)
        row, plan = trace[-1]
        print(drag, response, plan["phase"], plan["block"], "MET", round(row["met"],2),
              "Ap", round(row["apoapsis_altitude"]), "Pe", round(row["periapsis_altitude"]),
              "dv", round(plan["dv"]), "q", round(max(r["dynamic_pressure"] for r,p in trace)),
              "erro", round(max(p["error"] for r,p in trace),2))
