"""Optional Numba-CUDA renderer. CPU rendering never imports this module.

Scene construction and BVH building stay on the host. Pixel/path integration
runs on the selected GPU; FP64 accumulation is used for both path precisions.
"""

import importlib.metadata
import time
import warnings
from contextlib import contextmanager
from dataclasses import asdict

import numpy as np

from scene import SceneBuffers
from tracer import camera_buffer


@contextmanager
def _cuda_compile_context():
    # numba-cuda 0.30.4's typing registry still imports np.row_stack, removed in
    # NumPy 2.5. Provide its exact old alias only during CUDA initialization /
    # compilation; do not downgrade NumPy or change the CPU implementation.
    missing = not hasattr(np, "row_stack")
    if missing:
        np.row_stack = np.vstack
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Grid size .*")
            yield
    finally:
        if missing and getattr(np, "row_stack", None) is np.vstack:
            del np.row_stack


def require_cuda(device_index=0):
    if not isinstance(device_index, int) or device_index < 0:
        raise ValueError("CUDA device index must be a nonnegative integer")
    try:
        from numba import cuda
        if not cuda.is_available():
            raise RuntimeError("CUDA driver/toolkit is not available")
        if device_index >= len(cuda.gpus):
            raise ValueError(f"CUDA device {device_index} does not exist")
        cuda.select_device(device_index)
        return cuda
    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError("CUDA initialization failed: " + str(exc)
                           + '. Use an NVIDIA GPU and install "numba-cuda[cu12]" in the active environment. '
                           + "CPU rendering remains available with --device cpu.") from exc


def cuda_info(device_index=0):
    cuda = require_cuda(device_index)
    dev = cuda.get_current_device()
    name = dev.name.decode() if isinstance(dev.name, bytes) else str(dev.name)
    free, total = cuda.current_context().get_memory_info()
    packages = {}
    for package in ("numba", "numba-cuda", "numpy", "cuda-bindings", "cuda-toolkit"):
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            packages[package] = None
    return {"device": "cuda", "backend": "numba-cuda", "gpu_index": device_index,
            "gpu_name": name, "compute_capability": list(dev.compute_capability),
            "free_memory_bytes": int(free), "total_memory_bytes": int(total),
            "packages": packages}


def _check_bvh(nodes):
    pending, visited, maximum = [(0, 1)], set(), 0
    while pending:
        node, depth = pending.pop()
        if node < 0 or node >= len(nodes) or node in visited:
            raise ValueError("CUDA requires a valid, acyclic BVH")
        visited.add(node)
        maximum = max(maximum, depth)
        if depth >= 128:
            raise ValueError("BVH is too deep for the CUDA traversal stack (128)")
        left, right, _, count = nodes[node]
        if count <= 0:
            pending.extend(((int(left), depth + 1), (int(right), depth + 1)))
    return maximum


def upload_scene(scene, precision="float32"):
    """Upload one immutable scene; callable after require_cuda()."""
    from numba import cuda
    if precision not in ("float32", "float64"):
        raise ValueError("CUDA precision must be float32 or float64")
    dtype = np.dtype(precision)
    arrays = []
    for name, value in zip(scene._fields, scene):
        a = np.ascontiguousarray(value, dtype=dtype if value.dtype.kind == "f" else value.dtype)
        if precision == "float32" and name in ("bvh_min", "bvh_max"):
            # Keep the acceleration bounds conservative after precision conversion.
            toward = np.float32(-np.inf if name == "bvh_min" else np.inf)
            a = np.nextafter(a, toward)
        arrays.append(cuda.to_device(a))
    return SceneBuffers(*arrays)


def render_cuda(scene, config, options, progress=None, pass_spp=8, aovs=None, *,
                precision="float32", device_index=0, threads_per_block=64,
                tile_pixels=16384, samples_per_launch=8, camera_override=None):
    options.validate()
    if precision not in ("float32", "float64"):
        raise ValueError("CUDA precision must be float32 or float64")
    if pass_spp < 1 or tile_pixels < 1 or samples_per_launch < 1:
        raise ValueError("CUDA pass, tile and sample batch sizes must be positive")
    if threads_per_block not in (32, 64, 128, 256):
        raise ValueError("CUDA block size must be 32, 64, 128 or 256")
    if not len(scene.v0) or not len(scene.materials):
        raise ValueError("CUDA scene must contain triangles and materials")
    if options.use_bvh:
        _check_bvh(scene.bvh_nodes)
    else:
        # Brute-force is supported for small comparisons without long WDDM
        # kernels. Its extra launches are intentional; the default is BVH.
        tile_pixels = min(tile_pixels, max(1, 250_000 // len(scene.v0)))
        samples_per_launch = 1
    cuda = require_cuda(device_index)
    info = cuda_info(device_index)
    dtype = np.dtype(precision)
    height, width = options.height, options.width
    pixels = width * height
    # Full images are global arrays; thread-local path/BVH stacks are bounded by
    # the pixel tile. This also supports large images without one stack per pixel
    # in a single enormous launch.
    estimated = sum(a.size * (dtype.itemsize if a.dtype.kind == "f" else a.dtype.itemsize) for a in scene)
    estimated += pixels * (3 * 8 * 2 + 2 * 8) + tile_pixels * 8192
    if estimated > info["free_memory_bytes"] * .85:
        raise ValueError("Insufficient free GPU memory for image and bounded path stacks; reduce resolution or CUDA tile size")
    started = time.perf_counter()
    dscene = upload_scene(scene, precision)
    camera = np.ascontiguousarray(camera_buffer(config, options) if camera_override is None
                                 else camera_override, dtype=dtype)
    if camera.shape != (5, 3) or not np.isfinite(camera).all():
        raise ValueError("CUDA camera must be a finite 5x3 camera buffer")
    flags = np.asarray([options.use_bvh, options.shadows, options.reflections, options.refraction,
                        options.indirect, options.textures, options.antialias, options.hard_shadows,
                        options.absorption], dtype=np.int64)
    dcamera, dflags = cuda.to_device(camera), cuda.to_device(flags)
    dimage = cuda.to_device(np.zeros((height, width, 3), dtype=np.float64))
    dmoments = cuda.to_device(np.zeros((height, width, 3), dtype=np.float64))
    dcounters = cuda.to_device(np.zeros((pixels, 2), dtype=np.int64))
    cuda.synchronize()
    transfer_seconds = time.perf_counter() - started
    from cuda_kernels import build_kernels
    kernel, _, _ = build_kernels(precision)
    warm_started = time.perf_counter()
    scratch = cuda.to_device(np.zeros((1, 1, 3), dtype=np.float64))
    scratch_moments = cuda.to_device(np.zeros((1, 1, 3), dtype=np.float64))
    scratch_counts = cuda.to_device(np.zeros((1, 2), dtype=np.int64))
    try:
        with _cuda_compile_context():
            kernel[1, threads_per_block](dscene, dcamera, dflags, 1, 1, options.spp, 0, 1,
                                        min(options.max_depth, 2), options.diffuse_bounces,
                                        options.light_samples, options.seed, scratch,
                                        scratch_moments, scratch_counts, 0, 1)
            cuda.synchronize()
    except Exception as exc:
        raise RuntimeError("CUDA kernel compilation/execution failed: " + str(exc)) from exc
    warm_seconds = time.perf_counter() - warm_started
    del scratch, scratch_moments, scratch_counts
    started = time.perf_counter()
    render_seconds = 0.
    with _cuda_compile_context():
        for first in range(0, options.spp, pass_spp):
            last = min(first + pass_spp, options.spp)
            batch_started = time.perf_counter()
            for sample_start in range(first, last, samples_per_launch):
                sample_stop = min(sample_start + samples_per_launch, last)
                for pixel_start in range(0, pixels, tile_pixels):
                    pixel_stop = min(pixel_start + tile_pixels, pixels)
                    blocks = (pixel_stop - pixel_start + threads_per_block - 1) // threads_per_block
                    kernel[blocks, threads_per_block](dscene, dcamera, dflags, width, height, options.spp,
                                                       sample_start, sample_stop, options.max_depth,
                                                       options.diffuse_bounces, options.light_samples,
                                                       options.seed, dimage, dmoments, dcounters,
                                                       pixel_start, pixel_stop)
            cuda.synchronize()
            render_seconds += time.perf_counter() - batch_started
            if progress:
                progress(last, options.spp, dimage.copy_to_host() / last, time.perf_counter() - started)
    transfer_started = time.perf_counter()
    linear = dimage.copy_to_host() / options.spp
    counters = dcounters.copy_to_host()
    if aovs is not None:
        moments = dmoments.copy_to_host()
        aovs["variance"] = np.maximum(0., moments / options.spp - linear * linear) / max(1, options.spp - 1)
    output_transfer_seconds = time.perf_counter() - transfer_started
    if not np.isfinite(linear).all():
        raise RuntimeError("CUDA produced non-finite radiance")
    stats = {**info, "options": asdict(options), "path_precision": precision,
             "accumulation_precision": "float64", "threads_per_block": threads_per_block,
             "tile_pixels": tile_pixels, "samples_per_launch": samples_per_launch,
             "warmup_seconds": warm_seconds, "host_to_device_seconds": transfer_seconds,
             "device_to_host_seconds": output_transfer_seconds,
             "render_seconds": render_seconds, "elapsed_seconds": time.perf_counter() - started,
             "render_timing": "kernel launches plus synchronization; excludes JIT, upload and progress copies",
             "rays": int(counters[:, 0].sum()), "triangle_tests": int(counters[:, 1].sum()),
             "linear_mean": linear.mean(axis=(0, 1)).tolist(), "linear_max": float(linear.max()),
             "rays_per_second": int(counters[:, 0].sum()) / max(render_seconds, 1e-12)}
    if camera_override is not None:
        stats["camera_override"] = camera.tolist()
    return linear, stats
