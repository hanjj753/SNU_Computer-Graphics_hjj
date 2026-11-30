"""Replay a pixel's original camera samples, without rendering a whole frame."""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'code'))
from cuda_backend import _cuda_compile_context, require_cuda, upload_scene
from cuda_kernels import build_pixel_probe
from scene import load_scene
from tracer import RenderOptions, camera_buffer


def replay(scene, config, options, x, y, precision='float32'):
    options.validate()
    if not 0 <= x < options.width or not 0 <= y < options.height:
        raise ValueError('pixel coordinates must be inside the image')
    cuda = require_cuda()
    pixel = y * options.width + x
    first_pixel = pixel // 64 * 64
    lane = pixel - first_pixel
    flags = np.array([options.use_bvh, options.shadows, options.reflections, options.refraction,
                      options.indirect, options.textures, options.antialias,
                      options.hard_shadows, options.absorption], dtype=np.int64)
    dscene = upload_scene(scene, precision)
    camera = cuda.to_device(np.asarray(camera_buffer(config, options), dtype=precision))
    dflags = cuda.to_device(flags)
    colors = cuda.to_device(np.zeros((options.spp, 64, 3), dtype=np.float64))
    counters = cuda.to_device(np.zeros((options.spp, 64, 2), dtype=np.int64))
    kernel = build_pixel_probe(precision)
    started = time.perf_counter()
    with _cuda_compile_context():
        for group in range(0, (options.spp + 7) // 8, 128):
            groups = min(128, (options.spp + 7) // 8 - group)
            kernel[groups, 64](dscene, camera, dflags, options.width, options.height,
                               options.spp, group, options.max_depth, options.diffuse_bounces,
                               options.light_samples, options.seed, first_pixel, colors, counters)
        cuda.synchronize()
    seconds = time.perf_counter() - started
    values = colors.copy_to_host()[:, lane, :]
    counts = counters.copy_to_host()[:, lane, :]
    if not np.isfinite(values).all():
        raise RuntimeError('Non-finite replay radiance')
    return values, counts, seconds


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--x', type=int, default=282)
    p.add_argument('--y', type=int, default=370)
    p.add_argument('--spp', type=int)
    p.add_argument('--width', type=int)
    p.add_argument('--height', type=int)
    source = p.add_mutually_exclusive_group()
    source.add_argument('--config', type=Path)
    source.add_argument('--reference', type=Path, help='replay the scene/options recorded in a render JSON')
    p.add_argument('--output', type=Path, default=ROOT / 'outputs' / 'cuda_pixel_replay.json')
    a = p.parse_args()
    reference = json.loads(a.reference.read_text(encoding='utf-8')) if a.reference else None
    settings = (reference['options'].copy() if reference else
                dict(width=640, height=480, spp=16384, max_depth=24,
                     diffuse_bounces=6, light_samples=4, seed=2026))
    for key in ('width', 'height', 'spp'):
        if getattr(a, key) is not None:
            settings[key] = getattr(a, key)
    options = RenderOptions(**settings)
    if reference:
        with tempfile.TemporaryDirectory(prefix='hw5-pixel-replay-') as folder:
            path = Path(folder) / 'scene.json'
            path.write_text(json.dumps(reference['scene']['config']), encoding='utf-8')
            scene, config, _ = load_scene(path)
    else:
        scene, config, _ = load_scene(a.config)
    print(f'Replaying ({a.x},{a.y}), {options.spp} spp; only its aligned 64-pixel context.', flush=True)
    values, counts, seconds = replay(scene, config, options, a.x, a.y)
    luminance = values @ np.array([.2126, .7152, .0722])
    largest = int(np.argmax(luminance))
    result = {'pixel_xy': [a.x, a.y], 'width': options.width, 'height': options.height, 'spp': options.spp,
              'mean_linear_rgb': values.mean(axis=0).tolist(), 'max_sample_rgb': values.max(axis=0).tolist(),
              'largest_sample_zero_based': largest, 'largest_sample_rgb': values[largest].tolist(),
              'sample_11442_rgb': values[11442].tolist() if options.spp > 11442 else None,
              'rays': int(counts[:, 0].sum()), 'triangle_tests': int(counts[:, 1].sum()),
              'seconds_including_probe_jit': seconds, 'scene_config': config,
              'full_frame_render_executed': False, 'denoising': False,
              'method': 'Original camera/RNG and 8-spp groups in aligned 64-pixel context; only selected pixel summarized.'}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
