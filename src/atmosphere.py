"""Interpolation on measured nodes. No simulator dependency."""
from bisect import bisect_right
from functools import lru_cache
from math import exp, log


@lru_cache(maxsize=32)
def slopes(nodes, column):
    """Shape-preserving cubic Hermite. Weighted harmonic slopes, limited ends."""
    h = [b[0]-a[0] for a,b in zip(nodes,nodes[1:])]
    d = [(b[column]-a[column])/width for a,b,width in zip(nodes,nodes[1:],h)]
    if len(d) == 1:
        return d*2

    def end(a,b,x,y):
        m = ((2*a+b)*x-a*y)/(a+b)
        if m*x <= 0:
            return 0.
        return 3*x if abs(m)>3*abs(x) else m

    result = [end(h[0],h[1],d[0],d[1])]
    for a,b,x,y in zip(h,h[1:],d,d[1:]):
        p,q = 2*b+a,2*a+b
        result.append((p+q)/(p/x+q/y) if x*y>0 else 0.)
    return (*result,end(h[-1],h[-2],d[-1],d[-2]))


def interpolate(nodes, altitude, method):
    i = bisect_right(nodes, altitude, key=lambda level: level[0])
    if not i or i == len(nodes):
        return tuple(nodes[0 if not i else -1][1:])
    a,b = nodes[i-1:i+1]
    width = b[0]-a[0]
    f = (altitude-a[0])/width

    def blend(column):
        x,y = a[column],b[column]
        if method=="log" and min(x,y)>0:
            return exp(log(x)*(1-f)+log(y)*f)
        if method=="monotone":
            m = slopes(nodes,column)
            z = x+(y-x)*f*f*(3-2*f)+width*f*(1-f)*((1-f)*m[i-1]-f*m[i])
            return min(max(x,y),max(min(x,y),z))
        if method not in ("linear","log"):
            raise ValueError("Interpolação desconhecida")
        return (1-f)*x+f*y
    return blend(1),blend(2)
