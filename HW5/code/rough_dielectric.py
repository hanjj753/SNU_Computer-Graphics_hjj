"""Isotropic GGX visible normals and correlated Smith sampling weights.

The interface sampler uses Fresnel branch probabilities and the usual eta^2
radiance factor in tracer.py. G/G1 is the remaining f*cos/pdf weight.
"""

import math
from numba import njit
from sampling import cross, dot, normalize


@njit(cache=True, inline='always')
def interface_roughness(material):
    return material[17] if len(material) > 17 else 0.0


@njit(cache=True)
def visible_ggx_normal(direction, normal, alpha, u, v):
    """Sample a microfacet visible from -direction; normal faces that viewer."""
    if alpha <= 0:
        return normal
    if abs(normal[2]) < .999:
        tangent = normalize((-normal[1], normal[0], 0.0))
    else:
        tangent = normalize((0.0, -normal[2], normal[1]))
    bitangent = cross(normal, tangent)
    wo = (-direction[0], -direction[1], -direction[2])
    h = normalize((alpha * dot(wo, tangent), alpha * dot(wo, bitangent), dot(wo, normal)))
    if h[2] < .99999:
        t1 = normalize((-h[1], h[0], 0.0))
    else:
        t1 = (1.0, 0.0, 0.0)
    t2 = cross(h, t1)
    radius, phi = math.sqrt(u), 2 * math.pi * v
    x, y = radius * math.cos(phi), radius * math.sin(phi)
    s = .5 * (1 + h[2])
    y = (1-s) * math.sqrt(max(0.0, 1-x*x)) + s*y
    z = math.sqrt(max(0.0, 1-x*x-y*y))
    nx = alpha * (x*t1[0] + y*t2[0] + z*h[0])
    ny = alpha * (x*t1[1] + y*t2[1] + z*h[1])
    nz = max(1e-6, x*t1[2] + y*t2[2] + z*h[2])
    return normalize((tangent[0]*nx + bitangent[0]*ny + normal[0]*nz,
                      tangent[1]*nx + bitangent[1]*ny + normal[1]*nz,
                      tangent[2]*nx + bitangent[2]*ny + normal[2]*nz))


@njit(cache=True, inline='always')
def ggx_lambda(cosine, alpha):
    c2 = max(1e-20, cosine*cosine)
    return .5 * (math.sqrt(1 + alpha*alpha * max(0.0, 1-c2) / c2) - 1)


@njit(cache=True, inline='always')
def ggx_sample_weight(normal, incoming, outgoing, alpha):
    lo = ggx_lambda(dot(normal, incoming), alpha)
    li = ggx_lambda(dot(normal, outgoing), alpha)
    return (1+lo) / (1+lo+li)
