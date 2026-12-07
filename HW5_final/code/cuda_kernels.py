"""CUDA device counterpart of the existing CPU path tracer.

The optical equations, RNG sequence and feature flags mirror the CPU modules.
CUDA uses bounded local stacks and explicit RGB operations instead of dynamic
NumPy allocations. CPU and CUDA support the same optical features.
"""

import math
from functools import lru_cache

import numpy as np
from numba import cuda, float32, float64, int32


@lru_cache(maxsize=2)
def _build_kernels(precision="float32"):
    if precision not in ("float32", "float64"):
        raise ValueError("CUDA precision must be float32 or float64")
    real = float32 if precision == "float32" else float64
    # Cast physical constants/sample coordinates explicitly: mixing Python
    # integers with float32 would otherwise promote some CUDA arithmetic to FP64.
    host_real = np.float32 if precision == "float32" else np.float64
    PI = real(math.pi)
    EPSILON = real(2e-6)
    ISOTROPIC_PDF = real(1. / (4. * math.pi))
    UNIFORM_MAX = host_real(np.nextafter(host_real(1.), host_real(0.)))

    @cuda.jit(device=True, inline=True)
    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    @cuda.jit(device=True, inline=True)
    def cross(a, b):
        return (real(a[1] * b[2] - a[2] * b[1]), real(a[2] * b[0] - a[0] * b[2]), real(a[0] * b[1] - a[1] * b[0]))

    @cuda.jit(device=True, inline=True)
    def normalize(v):
        length = math.sqrt(max(real(1e-30), dot(v, v)))
        return (real(v[0] / length), real(v[1] / length), real(v[2] / length))

    @cuda.jit(device=True, inline=True)
    def reflect(direction, normal):
        c = real(2.0) * dot(direction, normal)
        return (real(direction[0] - c * normal[0]), real(direction[1] - c * normal[1]), real(direction[2] - c * normal[2]))

    @cuda.jit(device=True, inline=False)
    def dielectric(direction, normal, eta_i, eta_t):
        """Exact unpolarized Fresnel and Snell; normal points into incident medium.

        Return (reflectance, transmitted direction, total internal reflection).
        Radiance transport's eta^2 factor is applied by the path integrator.
        """
        ci = min(real(1.0), max(real(0.0), -dot(direction, normal)))
        eta = eta_i / eta_t
        st2 = eta * eta * max(real(0.0), real(1.0) - ci * ci)
        if st2 >= real(1.0):
            return (real(1.0), (real(0.0), real(0.0), real(0.0)), True)
        ct = math.sqrt(real(1.0) - st2)
        rs = (eta_i * ci - eta_t * ct) / max(real(1e-20), eta_i * ci + eta_t * ct)
        rp = (eta_t * ci - eta_i * ct) / max(real(1e-20), eta_t * ci + eta_i * ct)
        f = real(0.5) * (rs * rs + rp * rp)
        k = eta * ci - ct
        transmitted = normalize((eta * direction[0] + k * normal[0], eta * direction[1] + k * normal[1], eta * direction[2] + k * normal[2]))
        return (f, transmitted, False)

    @cuda.jit(device=True, inline=True)
    def random_float(state):
        state = np.uint32(state ^ state << np.uint32(13))
        state = np.uint32(state ^ state >> np.uint32(17))
        state = np.uint32(state ^ state << np.uint32(5))
        return state, min(UNIFORM_MAX, (real(state) + real(0.5)) / real(4294967296.0))

    @cuda.jit(device=True, inline=False)
    def sample_seed(pixel, sample, seed):
        state = np.uint32((pixel + 1) * 747796405 + (sample + 1) * 2891336453 + seed)
        state = np.uint32((state ^ state >> np.uint32(16)) * np.uint32(2246822519))
        state = np.uint32((state ^ state >> np.uint32(13)) * np.uint32(3266489917))
        state = np.uint32(state ^ state >> np.uint32(16))
        if state == 0:
            state = np.uint32(1)
        return state

    @cuda.jit(device=True, inline=True)
    def local_to_world(axis, x, y, z):
        if abs(axis[2]) < real(0.999):
            tangent = normalize((-axis[1], axis[0], real(0.0)))
        else:
            tangent = normalize((real(0.0), -axis[2], axis[1]))
        bitangent = cross(axis, tangent)
        return normalize((tangent[0] * x + bitangent[0] * y + axis[0] * z, tangent[1] * x + bitangent[1] * y + axis[1] * z, tangent[2] * x + bitangent[2] * y + axis[2] * z))

    @cuda.jit(device=True, inline=True)
    def cosine_direction(normal, u, v):
        radius = math.sqrt(u)
        angle = real(2.0) * PI * v
        return local_to_world(normal, radius * math.cos(angle), radius * math.sin(angle), math.sqrt(max(real(0.0), real(1.0) - u)))

    @cuda.jit(device=True, inline=True)
    def phong_direction(axis, exponent, u, v):
        z = u ** (real(1.0) / (exponent + real(1.0)))
        radius = math.sqrt(max(real(0.0), real(1.0) - z * z))
        angle = real(2.0) * PI * v
        return local_to_world(axis, radius * math.cos(angle), radius * math.sin(angle), z)

    @cuda.jit(device=True, inline=True)
    def interface_roughness(material):
        return material[17] if len(material) > 17 else real(0.0)

    @cuda.jit(device=True, inline=False)
    def visible_ggx_normal(direction, normal, alpha, u, v):
        if abs(normal[2]) < real(.999):
            tangent = normalize((-normal[1], normal[0], real(0.0)))
        else:
            tangent = normalize((real(0.0), -normal[2], normal[1]))
        bitangent = cross(normal, tangent)
        wo = (-direction[0], -direction[1], -direction[2])
        h = normalize((alpha*dot(wo, tangent), alpha*dot(wo, bitangent), dot(wo, normal)))
        if h[2] < real(.99999):
            t1 = normalize((-h[1], h[0], real(0.0)))
        else:
            t1 = (real(1.0), real(0.0), real(0.0))
        t2 = cross(h, t1)
        radius, phi = math.sqrt(u), real(2.0)*PI*v
        x, y = radius*math.cos(phi), radius*math.sin(phi)
        s = real(.5)*(real(1.0)+h[2])
        y = (real(1.0)-s)*math.sqrt(max(real(0.0),real(1.0)-x*x))+s*y
        z = math.sqrt(max(real(0.0),real(1.0)-x*x-y*y))
        nx = alpha*(x*t1[0]+y*t2[0]+z*h[0])
        ny = alpha*(x*t1[1]+y*t2[1]+z*h[1])
        nz = max(real(1e-6),x*t1[2]+y*t2[2]+z*h[2])
        return normalize((tangent[0]*nx+bitangent[0]*ny+normal[0]*nz,
                          tangent[1]*nx+bitangent[1]*ny+normal[1]*nz,
                          tangent[2]*nx+bitangent[2]*ny+normal[2]*nz))

    @cuda.jit(device=True, inline=True)
    def ggx_lambda(cosine, alpha):
        c2 = max(real(1e-20),cosine*cosine)
        return real(.5)*(math.sqrt(real(1.0)+alpha*alpha*max(real(0.0),real(1.0)-c2)/c2)-real(1.0))

    @cuda.jit(device=True, inline=True)
    def ggx_sample_weight(normal, incoming, outgoing, alpha):
        lo = ggx_lambda(dot(normal,incoming),alpha)
        li = ggx_lambda(dot(normal,outgoing),alpha)
        return (real(1.0)+lo)/(real(1.0)+lo+li)

    @cuda.jit(device=True, inline=True)
    def power_heuristic(a, b):
        a, b = real(a), real(b)
        return a * a / max(real(1e-30), a * a + b * b)

    @cuda.jit(device=True, inline=True)
    def emitter_weight(light, cosine):
        """Peak-radiance cosine-power emission; old 8-value lights are Lambertian."""
        power = light[8] if len(light) > 8 else real(0.0)
        return max(real(0.0), cosine) ** power

    @cuda.jit(device=True, inline=False)
    def radical_inverse(value):
        result, factor = (real(0.0), real(0.5))
        while value:
            result += (value & 1) * factor
            value >>= 1
            factor *= real(0.5)
        return result

    @cuda.jit(device=True, inline=True)
    def scattering_coefficient(material):
        return material[15] if len(material) > 15 else real(0.0)

    @cuda.jit(device=True, inline=True)
    def free_flight(sigma_s, uniform):
        if sigma_s <= real(0.0):
            return real(1e+30)
        return -math.log(max(real(1e-15), real(1.0) - uniform)) / sigma_s

    @cuda.jit(device=True, inline=True)
    def isotropic_direction(u, v):
        z = real(1.0) - real(2.0) * u
        radius = math.sqrt(max(real(0.0), real(1.0) - z * z))
        phi = real(2.0) * math.pi * v
        return (real(radius * math.cos(phi)), real(radius * math.sin(phi)), real(z))

    @cuda.jit(device=True, inline=True)
    def shell_connection_distance(material, distance, outside_cosine):
        """Approximate refracted optical length for a straight thin-shell connection.

        The shell thickness is derived from the cup geometry. This correction is
        only used for direct light sampled from a scattering event, not camera rays.
        """
        thickness = material[16] if len(material) > 16 else real(0.0)
        if thickness <= real(0.0):
            return distance
        cosine = min(real(1.0), max(real(0.0), abs(outside_cosine)))
        inside_cosine = math.sqrt(max(real(1e-12), real(1.0) - (real(1.0) - cosine * cosine) / (material[6] * material[6])))
        return min(distance * cosine, thickness) / inside_cosine

    @cuda.jit(device=True, inline=True)
    def triangle_hit(origin, direction, v0, e1, e2, limit):
        """Two-sided Möller–Trumbore; return t, u, v (t<0 means miss)."""
        px = direction[1] * e2[2] - direction[2] * e2[1]
        py = direction[2] * e2[0] - direction[0] * e2[2]
        pz = direction[0] * e2[1] - direction[1] * e2[0]
        det = e1[0] * px + e1[1] * py + e1[2] * pz
        if abs(det) < real(1e-12):
            return (-real(1.0), real(0.0), real(0.0))
        inv = real(1.0) / det
        tx, ty, tz = (origin[0] - v0[0], origin[1] - v0[1], origin[2] - v0[2])
        u = (tx * px + ty * py + tz * pz) * inv
        if u < -real(1e-09) or u > real(1.0) + real(1e-09):
            return (-real(1.0), real(0.0), real(0.0))
        qx, qy, qz = (ty * e1[2] - tz * e1[1], tz * e1[0] - tx * e1[2], tx * e1[1] - ty * e1[0])
        v = (direction[0] * qx + direction[1] * qy + direction[2] * qz) * inv
        if v < -real(1e-09) or u + v > real(1.0) + real(1e-09):
            return (-real(1.0), real(0.0), real(0.0))
        t = (e2[0] * qx + e2[1] * qy + e2[2] * qz) * inv
        if t <= EPSILON or t > limit:
            return (-real(1.0), real(0.0), real(0.0))
        return (t, u, v)

    @cuda.jit(device=True, inline=True)
    def aabb_hit(origin, direction, lo, hi, limit):
        near, far = (real(0.0), limit)
        for axis in range(3):
            if abs(direction[axis]) < real(1e-15):
                if origin[axis] < lo[axis] or origin[axis] > hi[axis]:
                    return -real(1.0)
            else:
                a = (lo[axis] - origin[axis]) / direction[axis]
                b = (hi[axis] - origin[axis]) / direction[axis]
                near = max(near, min(a, b))
                far = min(far, max(a, b))
                if far < near:
                    return -real(1.0)
        return near

    @cuda.jit(device=True, inline=False)
    def intersect(origin, direction, scene, use_bvh, limit, skip_triangle):
        # Older CUDA compilers do not fold omitted device-function arguments.
        # Keep this signature and every device call fully explicit.
        limit = real(limit)
        closest, hit, hu, hv, tests = (limit, -1, real(0.0), real(0.0), 0)
        if not use_bvh:
            for index in range(len(scene.v0)):
                if index == skip_triangle:
                    continue
                t, u, v = triangle_hit(origin, direction, scene.v0[index], scene.e1[index], scene.e2[index], closest)
                tests += 1
                if t > real(0.0) and (t < closest or hit < 0 or (t == closest and index < hit)):
                    closest, hit, hu, hv = (t, index, u, v)
            return (closest, hit, hu, hv, tests)
        stack = cuda.local.array(128, int32)
        stack[0], size = (0, 1)
        while size > 0:
            size -= 1
            node = stack[size]
            if aabb_hit(origin, direction, scene.bvh_min[node], scene.bvh_max[node], closest) < real(0.0):
                continue
            left = scene.bvh_nodes[node, 0]
            right = scene.bvh_nodes[node, 1]
            offset = scene.bvh_nodes[node, 2]
            count = scene.bvh_nodes[node, 3]
            if count > 0:
                for slot in range(offset, offset + count):
                    index = scene.bvh_indices[slot]
                    if index == skip_triangle:
                        continue
                    t, u, v = triangle_hit(origin, direction, scene.v0[index], scene.e1[index], scene.e2[index], closest)
                    tests += 1
                    if t > real(0.0) and (t < closest or hit < 0 or (t == closest and index < hit)):
                        closest, hit, hu, hv = (t, index, u, v)
            else:
                a = aabb_hit(origin, direction, scene.bvh_min[left], scene.bvh_max[left], closest)
                b = aabb_hit(origin, direction, scene.bvh_min[right], scene.bvh_max[right], closest)
                if a >= real(0.0) and b >= real(0.0):
                    if a < b:
                        stack[size], stack[size + 1] = (right, left)
                    else:
                        stack[size], stack[size + 1] = (left, right)
                    size += 2
                elif a >= real(0.0):
                    stack[size], size = (left, size + 1)
                elif b >= real(0.0):
                    stack[size], size = (right, size + 1)
        return (closest, hit, hu, hv, tests)

    @cuda.jit(device=True, inline=False)
    def texture_color(scene, texture, u, v):
        offset = scene.texture_info[texture, 0]
        width = scene.texture_info[texture, 1]
        height = scene.texture_info[texture, 2]
        x = min(real(1.0), max(real(0.0), real(u))) * real(width - 1)
        y = (real(1.0) - min(real(1.0), max(real(0.0), real(v)))) * real(height - 1)
        x0, y0 = (int(x), int(y))
        x1, y1 = (min(x0 + 1, width - 1), min(y0 + 1, height - 1))
        tx, ty = (x - real(x0), y - real(y0))
        result = cuda.local.array(3, real)
        for c in range(3):
            a = scene.texture_pixels[offset + y0 * width + x0, c] * (real(1.0) - tx) + scene.texture_pixels[offset + y0 * width + x1, c] * tx
            b = scene.texture_pixels[offset + y1 * width + x0, c] * (real(1.0) - tx) + scene.texture_pixels[offset + y1 * width + x1, c] * tx
            result[c] = a * (real(1.0) - ty) + b * ty
        return (result[0], result[1], result[2])

    @cuda.jit(device=True, inline=True)
    def offset_origin(point, geometric_normal, direction):
        sign = real(1.0) if dot(geometric_normal, direction) >= real(0.0) else -real(1.0)
        return (real(point[0] + geometric_normal[0] * EPSILON * real(4.0) * sign), real(point[1] + geometric_normal[1] * EPSILON * real(4.0) * sign), real(point[2] + geometric_normal[2] * EPSILON * real(4.0) * sign))

    @cuda.jit(device=True, inline=False)
    def medium_transition(media, size, material_id, entering, materials):
        """Resolve IORs and the stack slot to remove on a transmitted exit."""
        eta_i = materials[media[size - 1], 6] if size else real(1.0)
        if entering:
            return (eta_i, materials[material_id, 6], -1)
        remove = -1
        for j in range(size - 1, -1, -1):
            if media[j] == material_id:
                remove = j
                break
        if remove >= 0:
            top = size - 1 if remove != size - 1 else size - 2
            eta_t = materials[media[top], 6] if top >= 0 else real(1.0)
        else:
            eta_i, eta_t = (materials[material_id, 6], eta_i)
        return (eta_i, eta_t, remove)

    @cuda.jit(device=True, inline=True)
    def update_media(media, size, material_id, entering, remove):
        if entering:
            media[size] = material_id
            size += 1
        elif remove >= 0:
            for j in range(remove, size - 1):
                media[j] = media[j + 1]
            size -= 1
        return size

    @cuda.jit(device=True, inline=False)
    def shadow_transmittance(origin, direction, distance, scene, flags, initial_media, initial_size, volume_connection):
        """Colored visibility along a straight light connection.

        Fresnel and Beer–Lambert account for thin plastic and water. Refractive
        bending of shadow paths (focused caustics) is intentionally not approximated
        by changing direction: that would no longer connect to the light sample.
        """
        trans = cuda.local.array(3, real)
        for channel in range(3):
            trans[channel] = real(1.0)
        media = cuda.local.array(132, int32)
        for slot in range(initial_size):
            media[slot] = initial_media[slot]
        size, remaining, tests, rays = (initial_size, distance, 0, 0)
        previous_hit = -1
        for _ in range(64):
            # A straight connection can cross a given planar triangle only once.
            # At grazing angles, FP32 origin rounding can report that same face
            # ahead again after an exit, repeatedly applying its eta^2 factor.
            t, hit, _, _, count = intersect(origin, direction, scene, flags[0] != 0,
                                            remaining, previous_hit)
            tests += count
            rays += 1
            segment = min(t, remaining)
            if size > 0 and volume_connection and (hit >= 0) and (scattering_coefficient(scene.materials[media[size - 1]]) > 0):
                segment = shell_connection_distance(scene.materials[media[size - 1]], segment, dot(direction, scene.geometric_normals[hit]))
            if size > 0:
                for channel in range(3):
                    trans[channel] *= math.exp(-scattering_coefficient(scene.materials[media[size - 1]]) * segment)
            if size > 0 and flags[8]:
                for c in range(3):
                    trans[c] *= math.exp(-scene.materials[media[size - 1], 7 + c] * segment)
            if hit < 0:
                return ((trans[0], trans[1], trans[2]), tests, rays)
            mid = scene.material_ids[hit]
            if int(scene.materials[mid, 5]) != 1 or not flags[3]:
                return ((real(0.0), real(0.0), real(0.0)), tests, rays)
            gn = scene.geometric_normals[hit]
            entering = dot(direction, gn) < 0
            n = (gn[0], gn[1], gn[2]) if entering else (-gn[0], -gn[1], -gn[2])
            eta_i, eta_t, remove = medium_transition(media, size, mid, entering, scene.materials)
            inactive = not entering and 0 <= remove < size - 1
            if inactive:
                fresnel, tir = real(0.0), False
            elif volume_connection and scattering_coefficient(scene.materials[mid]) > real(0.0):
                interface_ratio = (eta_i - eta_t) / (eta_i + eta_t)
                fresnel = interface_ratio * interface_ratio
                tir = False
            else:
                fresnel, _, tir = dielectric(direction, n, eta_i, eta_t)
            if tir:
                return ((real(0.0), real(0.0), real(0.0)), tests, rays)
            if not flags[2]:
                fresnel = real(0.0)
            if not inactive:
                for channel in range(3):
                    trans[channel] *= (real(1.0) - fresnel) * (real(1.0) - scene.materials[mid, 14])
            if volume_connection:
                for channel in range(3):
                    trans[channel] *= (eta_i / eta_t) * (eta_i / eta_t)
            size = update_media(media, size, mid, entering, remove)
            previous_hit = hit
            advance = t + EPSILON * real(4.0)
            origin = (origin[0] + direction[0] * advance, origin[1] + direction[1] * advance, origin[2] + direction[2] * advance)
            remaining -= advance
            if remaining <= EPSILON:
                return ((trans[0], trans[1], trans[2]), tests, rays)
        return ((real(0.0), real(0.0), real(0.0)), tests, rays)

    @cuda.jit(device=True, inline=True)
    def bsdf_pdf(normal, reflected, wi, ks, exponent, specular_probability):
        diffuse_pdf = max(real(0.0), dot(normal, wi)) / PI
        glossy_pdf = (exponent + real(1.0)) / (real(2.0) * PI) * max(real(0.0), dot(reflected, wi)) ** exponent
        return (real(1.0) - specular_probability) * diffuse_pdf + specular_probability * glossy_pdf

    @cuda.jit(device=True, inline=True)
    def brdf_channel(albedo, ks, exponent, reflected_cosine):
        return albedo * (real(1.0) - ks) / PI + ks * (exponent + real(2.0)) / (real(2.0) * PI) * reflected_cosine ** exponent

    @cuda.jit(device=True, inline=True)
    def direct_brdf(albedo, ks, exponent, reflected_cosine, mis_weight, diffuse_continuation):
        diffuse = albedo * (real(1.0) - ks) / PI
        glossy = ks * (exponent + real(2.0)) / (real(2.0) * PI) * reflected_cosine ** exponent
        return (diffuse + glossy) * mis_weight if diffuse_continuation else diffuse + glossy * mis_weight

    @cuda.jit(device=True, inline=False)
    def volume_direct(point, scene, flags, media, media_size, light_samples, can_continue, state):
        result = cuda.local.array(3, real)
        for channel in range(3):
            result[channel] = real(0.0)
        triangle_tests, rays = (0, 0)
        side = int(math.sqrt(real(light_samples)))
        for sample in range(light_samples):
            state, a = random_float(state)
            state, b = random_float(state)
            if flags[7]:
                a, b = (real(0.5), real(0.5))
            elif side * side == light_samples:
                a, b = ((real(sample % side) + a) / real(side), (real(sample // side) + b) / real(side))
            wi = (scene.light[0] + (a - real(0.5)) * scene.light[3] - point[0], scene.light[1] - point[1], scene.light[2] + (b - real(0.5)) * scene.light[4] - point[2])
            distance2 = dot(wi, wi)
            distance = math.sqrt(distance2)
            wi = (wi[0] / distance, wi[1] / distance, wi[2] / distance)
            if wi[1] <= 0:
                continue
            visibility = (real(1.0), real(1.0), real(1.0))
            if flags[1]:
                visibility, tests, count = shadow_transmittance(point, wi, distance - EPSILON * real(8.0), scene, flags, media, media_size, True)
                triangle_tests += tests
                rays += count
            light_pdf = distance2 / (wi[1] * scene.light[3] * scene.light[4])
            weight = power_heuristic(real(light_samples) * light_pdf, ISOTROPIC_PDF) if can_continue and (not flags[7]) else real(1.0)
            for c in range(3):
                result[c] += ISOTROPIC_PDF * scene.light[5 + c] * emitter_weight(scene.light, wi[1]) * visibility[c] * weight / (light_pdf * real(light_samples))
        return ((result[0], result[1], result[2]), state, triangle_tests, rays)

    @cuda.jit(device=True, inline=False)
    def trace_path(origin, direction, scene, flags, max_depth, diffuse_limit, light_samples, state):
        radiance = cuda.local.array(3, real)
        for channel in range(3):
            radiance[channel] = real(0.0)
        throughput = cuda.local.array(3, real)
        for channel in range(3):
            throughput[channel] = real(1.0)
        media = cuda.local.array(132, int32)
        media_size = 0
        previous_delta, previous_pdf, previous_samples = (True, real(0.0), 1)
        diffuse_depth, ray_count, triangle_tests = (0, 0, 0)
        eta_scale = real(1.0)
        for depth in range(max_depth):
            t, hit, u, v, tests = intersect(origin, direction, scene, flags[0] != 0,
                                           real(1e+30), -1)
            ray_count += 1
            triangle_tests += tests
            if hit < 0:
                break
            if media_size > 0:
                current = scene.materials[media[media_size - 1]]
                sigma_s = scattering_coefficient(current)
                if sigma_s > 0:
                    state, uniform = random_float(state)
                    distance = free_flight(sigma_s, uniform)
                    if distance < t:
                        if flags[8]:
                            for c in range(3):
                                throughput[c] *= math.exp(-current[7 + c] * distance)
                        point = (origin[0] + direction[0] * distance, origin[1] + direction[1] * distance, origin[2] + direction[2] * distance)
                        can_continue = flags[4] != 0 and diffuse_depth < diffuse_limit and (depth + 1 < max_depth)
                        direct, state, tests, rays = volume_direct(point, scene, flags, media, media_size, light_samples, can_continue, state)
                        for channel in range(3):
                            radiance[channel] += throughput[channel] * direct[channel]
                        triangle_tests += tests
                        ray_count += rays
                        if not can_continue:
                            break
                        state, a = random_float(state)
                        state, b = random_float(state)
                        direction = isotropic_direction(a, b)
                        origin = point
                        diffuse_depth += 1
                        previous_delta, previous_pdf, previous_samples = (False, ISOTROPIC_PDF, light_samples)
                        if depth >= 4:
                            survival = min(real(0.95), max(real(0.05), max(throughput[0], throughput[1], throughput[2]) * eta_scale))
                            state, coin = random_float(state)
                            if coin > survival:
                                break
                            for channel in range(3):
                                throughput[channel] /= survival
                        continue
            if media_size > 0 and flags[8]:
                for c in range(3):
                    throughput[c] *= math.exp(-scene.materials[media[media_size - 1], 7 + c] * t)
            mid = scene.material_ids[hit]
            mat = scene.materials[mid]
            point = (origin[0] + direction[0] * t, origin[1] + direction[1] * t, origin[2] + direction[2] * t)
            gn = scene.geometric_normals[hit]
            entering = dot(direction, gn) < real(0.0)
            geometric_normal = (gn[0], gn[1], gn[2]) if entering else (-gn[0], -gn[1], -gn[2])
            w = real(1.0) - u - v
            ns = scene.normals[hit]
            normal = normalize((ns[0, 0] * w + ns[1, 0] * u + ns[2, 0] * v, ns[0, 1] * w + ns[1, 1] * u + ns[2, 1] * v, ns[0, 2] * w + ns[1, 2] * u + ns[2, 2] * v))
            if not entering:
                normal = (-normal[0], -normal[1], -normal[2])
            if dot(normal, direction) >= -real(1e-05):
                normal = geometric_normal
            kind = int(mat[5])
            if kind == 2:
                if entering:
                    weight = real(1.0)
                    if not previous_delta:
                        light_pdf = t * t / max(real(1e-20), abs(direction[1]) * scene.light[3] * scene.light[4])
                        weight = power_heuristic(previous_pdf, real(previous_samples) * light_pdf)
                        if flags[7]:
                            weight = real(0.0)
                    for c in range(3):
                        radiance[c] += throughput[c] * mat[11 + c] * emitter_weight(scene.light, -dot(direction, gn)) * weight
                break
            diffuse_interface = False
            if kind == 1 and flags[3]:
                eta_i, eta_t, remove = medium_transition(media, media_size, mid, entering, scene.materials)
                if not entering and 0 <= remove < media_size - 1:
                    media_size = update_media(media, media_size, mid, entering, remove)
                    origin = offset_origin(point, gn, direction)
                    continue
                state, mixture_coin = random_float(state)
                diffuse_interface = mixture_coin < mat[14]
            if kind == 1 and flags[3] and (not diffuse_interface):
                alpha = interface_roughness(mat) if eta_i != eta_t else real(0.0)
                macro_normal, incoming = normal, direction
                if alpha > real(0.0):
                    state, a = random_float(state)
                    state, b = random_float(state)
                    normal = visible_ggx_normal(direction, normal, alpha, a, b)
                fresnel, transmitted, tir = dielectric(direction, normal, eta_i, eta_t)
                if alpha == real(0.0) and not tir and dot(transmitted, geometric_normal) >= real(0.0):
                    normal = geometric_normal
                    fresnel, transmitted, tir = dielectric(direction, normal, eta_i, eta_t)
                if not flags[2] and (not tir):
                    fresnel = real(0.0)
                state, coin = random_float(state)
                if coin < fresnel or tir:
                    direction = reflect(direction, normal)
                    if dot(direction, geometric_normal) <= 0:
                        if alpha > real(0.0):
                            break
                        direction = reflect(direction, geometric_normal)
                else:
                    direction = transmitted
                    if alpha > real(0.0) and dot(direction, geometric_normal) >= real(0.0):
                        break
                    media_size = update_media(media, media_size, mid, entering, remove)
                    ratio = eta_i / eta_t
                    ratio = ratio * ratio
                    for channel in range(3):
                        throughput[channel] *= ratio
                    eta_scale /= ratio
                if alpha > real(0.0):
                    if dot(macro_normal,direction)*dot(geometric_normal,direction) <= real(0.0):
                        break
                    weight = ggx_sample_weight(macro_normal,incoming,direction,alpha)
                    for channel in range(3):
                        throughput[channel] *= weight
                origin = offset_origin(point, gn, direction)
                previous_delta, previous_pdf = (True, real(0.0))
                continue
            albedo = cuda.local.array(3, real)
            for channel in range(3):
                albedo[channel] = mat[channel]
            if kind == 1 and (not diffuse_interface):
                albedo[0], albedo[1], albedo[2] = (real(0.65), real(0.68), real(0.72))
            if flags[5] and int(mat[10]) >= 0:
                uv = scene.uvs[hit]
                tu, tv = (uv[0, 0] * w + uv[1, 0] * u + uv[2, 0] * v, uv[0, 1] * w + uv[1, 1] * u + uv[2, 1] * v)
                texture_value = texture_color(scene, int(mat[10]), tu, tv)
                for channel in range(3):
                    albedo[channel] *= texture_value[channel]
            ks = mat[3] if flags[2] else real(0.0)
            exponent = mat[4]
            reflected = normalize(reflect(direction, normal))
            can_diffuse = flags[4] != 0 and diffuse_depth < diffuse_limit
            p_spec = min(real(0.8), max(real(0.1), ks)) if ks > real(0.0) else real(0.0)
            if not can_diffuse:
                p_spec = real(1.0) if ks > real(0.0) else real(0.0)
            can_continue = depth + 1 < max_depth and (can_diffuse or ks > 0)
            direct_samples = light_samples if depth == 0 else 1
            side = int(math.sqrt(real(direct_samples)))
            for sample in range(direct_samples):
                state, a = random_float(state)
                state, b = random_float(state)
                if flags[7]:
                    a, b = (real(0.5), real(0.5))
                elif side * side == direct_samples:
                    a, b = ((real(sample % side) + a) / real(side), (real(sample // side) + b) / real(side))
                lx = scene.light[0] + (a - real(0.5)) * scene.light[3]
                ly = scene.light[1]
                lz = scene.light[2] + (b - real(0.5)) * scene.light[4]
                wi = (lx - point[0], ly - point[1], lz - point[2])
                distance2 = dot(wi, wi)
                distance = math.sqrt(distance2)
                wi = (wi[0] / distance, wi[1] / distance, wi[2] / distance)
                cosine, light_cosine = (max(real(0.0), dot(normal, wi)), max(real(0.0), wi[1]))
                if cosine <= 0 or light_cosine <= 0 or dot(geometric_normal, wi) <= 0:
                    continue
                visibility = (real(1.0), real(1.0), real(1.0))
                if flags[1]:
                    shadow_origin = (point[0] + wi[0] * EPSILON * real(4.0), point[1] + wi[1] * EPSILON * real(4.0), point[2] + wi[2] * EPSILON * real(4.0))
                    visibility, count, rays = shadow_transmittance(shadow_origin, wi, distance - EPSILON * real(8.0), scene, flags, media, media_size, False)
                    triangle_tests += count
                    ray_count += rays
                light_pdf = distance2 / (light_cosine * scene.light[3] * scene.light[4])
                pdf = bsdf_pdf(normal, reflected, wi, ks, exponent, p_spec)
                if not can_diffuse:
                    pdf = (exponent + real(1.0)) / (real(2.0) * PI) * max(real(0.0), dot(reflected, wi)) ** exponent if ks > 0 else real(0.0)
                weight = power_heuristic(real(direct_samples) * light_pdf, pdf) if can_continue and (not flags[7]) else real(1.0)
                spec_cos = max(real(0.0), dot(reflected, wi))
                for c in range(3):
                    brdf = direct_brdf(albedo[c], ks, exponent, spec_cos, weight, can_diffuse)
                    radiance[c] += throughput[c] * brdf * scene.light[5 + c] * emitter_weight(scene.light, light_cosine) * visibility[c] * cosine / (light_pdf * real(direct_samples))
            if not can_continue:
                break
            state, coin = random_float(state)
            state, a = random_float(state)
            state, b = random_float(state)
            if coin < p_spec:
                new_direction = phong_direction(reflected, exponent, a, b)
            else:
                new_direction = cosine_direction(normal, a, b)
                diffuse_depth += 1
            cosine = max(real(0.0), dot(normal, new_direction))
            if cosine <= 0 or dot(geometric_normal, new_direction) <= 0:
                break
            pdf = bsdf_pdf(normal, reflected, new_direction, ks, exponent, p_spec)
            glossy = max(real(0.0), dot(reflected, new_direction))
            for c in range(3):
                brdf = brdf_channel(albedo[c], ks, exponent, glossy)
                if not can_diffuse:
                    brdf = ks * (exponent + real(2.0)) / (real(2.0) * PI) * glossy ** exponent
                throughput[c] *= brdf * cosine / max(real(1e-30), pdf)
            previous_delta, previous_pdf, previous_samples = (False, pdf, direct_samples)
            direction = new_direction
            origin = offset_origin(point, gn, direction)
            if depth >= 4:
                survival = min(real(0.95), max(real(0.05), max(throughput[0], throughput[1], throughput[2]) * eta_scale))
                state, coin = random_float(state)
                if coin > survival:
                    break
                for channel in range(3):
                    throughput[channel] /= survival
        return ((radiance[0], radiance[1], radiance[2]), ray_count, triangle_tests)

    @cuda.jit(device=True, inline=True)
    def camera_ray(camera, width, height, x, y, jx, jy, lens_u, lens_v):
        scale = camera[4, 0]
        sx = (real(2.0) * (x + jx) / width - real(1.0)) * width / height * scale
        sy = (real(1.0) - real(2.0) * (y + jy) / height) * scale
        d = normalize((camera[1, 0] + sx * camera[2, 0] + sy * camera[3, 0], camera[1, 1] + sx * camera[2, 1] + sy * camera[3, 1], camera[1, 2] + sx * camera[2, 2] + sy * camera[3, 2]))
        origin = (camera[0, 0], camera[0, 1], camera[0, 2])
        if camera[4, 1] > real(0.0):
            r, angle = (camera[4, 1] * math.sqrt(lens_u), real(2.0) * PI * lens_v)
            dx, dy = (r * math.cos(angle), r * math.sin(angle))
            distance = camera[4, 2] / dot(d, camera[1])
            focus = (origin[0] + d[0] * distance, origin[1] + d[1] * distance, origin[2] + d[2] * distance)
            origin = (origin[0] + dx * camera[2, 0] + dy * camera[3, 0], origin[1] + dx * camera[2, 1] + dy * camera[3, 1], origin[2] + dx * camera[2, 2] + dy * camera[3, 2])
            d = normalize((focus[0] - origin[0], focus[1] - origin[1], focus[2] - origin[2]))
        return (origin, d)

    @cuda.jit
    def render_pass(scene, camera, flags, width, height, total_spp, start, stop,
                    max_depth, diffuse_limit, light_samples, seed, image,
                    counters, pixel_start, pixel_stop):
        pixel = pixel_start + cuda.grid(1)
        if pixel >= pixel_stop:
            return
        x, y = pixel % width, pixel // width
        side = int(math.sqrt(real(total_spp)))
        for sample in range(start, stop):
            state = sample_seed(pixel, sample, seed)
            state, a = random_float(state)
            state, b = random_float(state)
            if flags[6]:
                if side * side == total_spp:
                    jx = (real(sample % side) + a) / real(side)
                    jy = (real(sample // side) + b) / real(side)
                else:
                    jx, jy = a, (radical_inverse(sample) + b) % real(1.)
            else:
                jx, jy = real(.5), real(.5)
            state, lu = random_float(state)
            state, lv = random_float(state)
            origin, direction = camera_ray(camera, real(width), real(height), real(x), real(y), jx, jy, lu, lv)
            color, rays, tests = trace_path(origin, direction, scene, flags, max_depth,
                                            diffuse_limit, light_samples, state)
            for channel in range(3):
                value = float64(color[channel])
                image[y, x, channel] += value
            counters[pixel, 0] += rays
            counters[pixel, 1] += tests

    @cuda.jit
    def trace_rays(scene, flags, origins, directions, seeds, max_depth, diffuse_limit,
                   light_samples, colors, counters):
        i = cuda.grid(1)
        if i >= origins.shape[0]:
            return
        origin = (real(origins[i, 0]), real(origins[i, 1]), real(origins[i, 2]))
        direction = (real(directions[i, 0]), real(directions[i, 1]), real(directions[i, 2]))
        color, rays, tests = trace_path(origin, direction, scene, flags, max_depth,
                                        diffuse_limit, light_samples, seeds[i])
        for channel in range(3):
            colors[i, channel] = color[channel]
        counters[i, 0], counters[i, 1] = rays, tests

    @cuda.jit
    def intersect_rays(scene, origins, directions, use_bvh, hits, values):
        i = cuda.grid(1)
        if i >= origins.shape[0]:
            return
        origin = (real(origins[i, 0]), real(origins[i, 1]), real(origins[i, 2]))
        direction = (real(directions[i, 0]), real(directions[i, 1]), real(directions[i, 2]))
        t, hit, u, v, tests = intersect(origin, direction, scene, use_bvh,
                                       real(1e+30), -1)
        hits[i] = hit
        values[i, 0], values[i, 1], values[i, 2], values[i, 3] = t, u, v, tests

    @cuda.jit
    def probe_pixel_block(scene, camera, flags, width, height, total_spp, first_group,
                          max_depth, diffuse_limit, light_samples, seed, pixel_start,
                          colors, counters):
        """Replay aligned 64-pixel blocks in independent original 8-spp groups.

        Keeping the original lane/sample grouping makes sparse probes comparable
        to a full render, while the independent groups still occupy the GPU.
        Every lane is recorded so the compiler retains the surrounding ray work.
        """
        lane = np.int64(cuda.threadIdx.x)
        pixel = pixel_start + lane
        if lane >= 64 or pixel >= width * height:
            return
        first = (first_group + np.int64(cuda.blockIdx.x)) * 8
        last = min(first + 8, total_spp)
        if first >= total_spp:
            return
        x, y = pixel % width, pixel // width
        side = int(math.sqrt(real(total_spp)))
        for sample in range(first, last):
            state = sample_seed(pixel, sample, seed)
            state, a = random_float(state)
            state, b = random_float(state)
            if flags[6]:
                if side * side == total_spp:
                    jx = (real(sample % side) + a) / real(side)
                    jy = (real(sample // side) + b) / real(side)
                else:
                    jx, jy = a, (radical_inverse(sample) + b) % real(1.)
            else:
                jx, jy = real(.5), real(.5)
            state, lu = random_float(state)
            state, lv = random_float(state)
            origin, direction = camera_ray(camera, real(width), real(height), real(x), real(y), jx, jy, lu, lv)
            color, rays, tests = trace_path(origin, direction, scene, flags, max_depth,
                                            diffuse_limit, light_samples, state)
            for channel in range(3):
                colors[sample, lane, channel] = float64(color[channel])
            counters[sample, lane, 0] = rays
            counters[sample, lane, 1] = tests

    return render_pass, trace_rays, intersect_rays, probe_pixel_block


def build_kernels(precision="float32"):
    """The three production render / ray / intersection entry points."""
    return _build_kernels(precision)[:3]


def build_pixel_probe(precision="float32"):
    """Diagnostic kernel; no full image or postprocessing is performed."""
    return _build_kernels(precision)[3]
