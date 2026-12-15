"""Offline KSP point mass model. SI, inertial X/Y/Z aligned at t=0."""
from .atmosphere import interpolate
from dataclasses import dataclass
from math import (acos, asin, atan2, cos, sin, hypot, sqrt, isfinite,
                  pi, sumprod, remainder)

from .physics import G0


@dataclass(frozen=True)
class World:
    name: str
    radius: float
    mu: float
    omega: float
    top: float = 0
    profile: tuple = ()  # (ASL, density, pressure), ascending
    interpolation: str = "log"

    def __post_init__(self):
        object.__setattr__(self,"profile",tuple(tuple(point) for point in self.profile))
        if self.interpolation not in ("linear","log","monotone"):
            raise ValueError("Interpolação desconhecida")


@dataclass(frozen=True)
class Craft:
    mass: float
    fuel: float
    thrust: float
    isp: float
    vacuum: float
    pressure: float
    fixed: bool = False
    stage: int = 0
    swivel: bool = False


@dataclass(frozen=True)
class Scenario:
    mode: str = "vertical"
    height: float = 0
    latitude: float = 0
    longitude: float = 0
    heading: float = pi/2
    speed: float = 0
    vertical: float = 0
    duration: float = 180
    step: float = .5
    power: float = 1
    second: float = 1
    switch: float = 1e6
    cutoff: float = 1e6
    tilt: float = 0
    turn: float = 10
    cd: float = .4
    area: float = 1
    density: float = 1
    bias: float = 0
    separation: float = 1e6
    discard: float = 0
    next_area: float = 1
    gamma: float = 0


def validate(w, c, s):
    for obj in (w, c, s):
        if any(not isfinite(v) for v in vars(obj).values() if isinstance(v, (float, int))):
            raise ValueError("Valor não finito")
    if (min(w.radius, w.mu, c.mass, s.step, s.duration) <= 0 or w.top < 0
            or s.mode not in ("vertical", "inclined", "orbit")
            or not 0 <= s.power <= 1 or not 0 <= s.second <= 1
            or abs(s.latitude) > pi/2 or s.duration/s.step > 30000
            or min(s.height, s.area, s.cd, s.speed, s.density, s.discard, s.next_area,
                   s.cutoff, s.switch, s.separation, s.turn, c.fuel) < 0
            or c.mass <= c.fuel + s.discard):
        raise ValueError("Estado, massa ou intervalo de integração inválido")
    if s.gamma and not 1 < s.gamma <= 2:
        raise ValueError("Razão de calores inválida")
    if w.top:
        if (len(w.profile) < 2 or w.profile[0][0] != 0 or w.profile[-1][0] < w.top
                or any(not all(isfinite(x) and x >= 0 for x in row) for row in w.profile)
                or any(a[0] >= b[0] for a,b in zip(w.profile,w.profile[1:]))):
            raise ValueError("Perfil atmosférico incompleto")
    if s.mode != "orbit":
        if min(c.fuel, c.thrust, c.isp, c.vacuum, s.power, s.cutoff) <= 0:
            raise ValueError("Propulsão sem dados suficientes")
        if c.fixed and (s.power != 1 or s.cutoff < s.duration or
                        (s.switch < s.duration and s.second != 1)):
            raise ValueError("Motor fixo requer potência integral até esgotamento")


def air(w, altitude):
    if altitude >= w.top or not w.top:
        return 0., 0.
    return interpolate(w.profile,max(0.,altitude),w.interpolation)


def clip(x):
    return max(-1., min(1., x))


def axis(lat, lon, head, tilt):
    north, east, up = cos(head)*sin(tilt), sin(head)*sin(tilt), cos(tilt)
    proj = cos(lat)*up - sin(lat)*north
    return (proj*cos(lon)-sin(lon)*east, sin(lat)*up+cos(lat)*north,
            proj*sin(lon)+cos(lon)*east)


def initial(w,c,s):
    r = w.radius+s.height
    up = axis(s.latitude,s.longitude,0,0)
    along = axis(s.latitude,s.longitude,s.heading,pi/2)
    x,y,z = (u*r for u in up)
    rotation = (0,0,0) if s.mode == "orbit" else (-w.omega*z,0,w.omega*x)
    vel = tuple(u*s.vertical+d*s.speed+v for u,d,v in zip(up,along,rotation))
    return (x,y,z,*vel,c.mass,0.)


def orbital(w, state):
    x,y,z,a,b,c = state[:6]
    r = hypot(x,y,z)
    h = (y*c-z*b,z*a-x*c,x*b-y*a)
    momentum = hypot(*h)
    energy = (a*a+b*b+c*c)/2-w.mu/r
    ecc = sqrt(max(0,1+2*energy*(momentum/w.mu)**2))
    peri = momentum**2/w.mu/(1+ecc)-w.radius
    return dict(energy=energy, momentum=momentum, eccentricity=ecc,
                inclination=acos(clip(-h[1]/momentum)) if momentum else None,
                periapsis=peri, apoapsis=-w.mu/(2*energy)*(1+ecc)-w.radius if energy < 0 else None,
                intersects=peri <= 0, atmospheric=w.top > 0 and peri < w.top)


def power_at(c,s,t,fuel):
    if s.mode == "orbit" or not fuel or t >= s.cutoff:
        return 0.
    return s.power if t < s.switch else s.second


def drag_area(s,t,mach,angle):
    """Extension point for a measured configuration / Mach / incidence law."""
    return s.cd * (s.area if t < s.separation else s.next_area)


def evaluate(w,c,s,t,state,power,details=False):
    x,y,z,a,b,d,m,loss = state
    r = hypot(x,y,z)
    lat,lon = asin(clip(y/r)), atan2(z,x)
    u,v,k = a+w.omega*z,b,d-w.omega*x
    speed = hypot(u,v,k)
    rho, pressure = air(w,r-w.radius)
    rho *= s.density
    q = .5*rho*speed**2
    mach = speed/sqrt(s.gamma*pressure/rho) if s.gamma and pressure*rho > 0 else None
    tilt = s.bias
    if s.mode == "inclined":
        tilt += s.tilt*min(1., t/s.turn if s.turn else 1.)
    direction = axis(lat,lon,s.heading,tilt)
    aoa = acos(clip(sumprod(direction,(u,v,k))/speed)) if speed else None
    drag = q*drag_area(s,t,mach,aoa)
    # Fixed mass flow at a given setting, Isp interpolated between pressure anchors.
    fraction = min(1.,pressure/c.pressure) if c.pressure > 0 else 0.
    isp = c.vacuum + (c.isp-c.vacuum)*fraction
    rate = c.thrust*power/(G0*c.isp) if power else 0.
    thrust = rate*G0*isp
    grav = w.mu/r**2
    dv = tuple(-grav*pos/r+thrust*unit/m-(drag*rel/(m*speed) if speed else 0)
               for pos,unit,rel in zip((x,y,z),direction,(u,v,k)))
    if not details:
        return (a,b,d,*dv,-rate,drag/m)
    longitude = remainder(lon-w.omega*t,2*pi)
    half = sin((lat-s.latitude)/2)**2+cos(lat)*cos(s.latitude)*sin((longitude-s.longitude)/2)**2
    arc = 2*asin(sqrt(min(1.,max(0.,half))))
    return dict(met=t, ut=t, mean_altitude=r-w.radius, speed=speed, vertical_speed=(x*a+y*b+z*d)/r,
                mass=m, thrust=thrust, throttle=power, twr=thrust/(m*grav), acceleration=hypot(*dv),
                propulsive=thrust/m, density=rho, pressure=pressure, dynamic_pressure=q, mach=mach,
                drag=drag, loss=loss, isp=isp if power else None, flow=rate,
                latitude=lat, longitude=longitude, distance=w.radius*arc, direction=direction,
                position=state[:3], velocity=state[3:6], stage=c.stage-int(t>=s.separation))


def advance(w,c,s,t,y,power,h):
    def slope(dt, state):
        return evaluate(w,c,s,t+dt,state,power)
    def shift(scale, k):
        return tuple(x+scale*v for x,v in zip(y,k))
    a = slope(0,y)
    b = slope(h/2,shift(h/2,a))
    d = slope(h/2,shift(h/2,b))
    # A discontinuity at the right endpoint belongs to the next step.
    e = slope(h*(1-1e-12),shift(h,d))
    return tuple(x+h*(i+2*j+2*k+l)/6 for x,i,j,k,l in zip(y,a,b,d,e))
