"""Small off-axis GPU renders for material/light previews, without a full frame."""

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'code'))
from cuda_backend import render_cuda
from image_io import save_render
from scene import load_scene
from tracer import RenderOptions, camera_buffer


def region_camera(config, bounds, full_size=(640, 480)):
    """Keep the original pinhole projection, cropping its pixel window."""
    width, height = full_size
    x0, y0, x1, y1 = bounds
    if not 0 <= x0 < x1 <= width or not 0 <= y0 < y1 <= height:
        raise ValueError('Region must be inside the reference image')
    camera = camera_buffer(config, RenderOptions(width=width, height=height))
    if camera[4, 1] != 0:
        raise ValueError('Region previews require a pinhole camera')
    sx = (2. * ((x0 + x1) / 2.) / width - 1.) * width / height * camera[4, 0]
    sy = (1. - 2. * ((y0 + y1) / 2.) / height) * camera[4, 0]
    camera[1] += sx * camera[2] + sy * camera[3]
    camera[4, 0] *= (y1 - y0) / height
    return camera


def render_region(scene, config, bounds, spp=1024, full_size=(640, 480)):
    x0, y0, x1, y1 = bounds
    camera = region_camera(config, bounds, full_size)
    options = RenderOptions(width=x1-x0, height=y1-y0, spp=spp, max_depth=24,
                            diffuse_bounces=6, light_samples=4, seed=2026)
    linear, stats = render_cuda(scene, config, options, pass_spp=128,
                                tile_pixels=131072, camera_override=camera)
    stats['crop_xyxy'] = list(bounds)
    stats['crop_reference_resolution'] = list(full_size)
    return linear, stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bounds', nargs=4, type=int, required=True, metavar=('X0','Y0','X1','Y1'))
    p.add_argument('--spp', type=int, default=1024)
    p.add_argument('--config', type=Path)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    scene, config, scene_info = load_scene(a.config)
    linear, stats = render_region(scene, config, a.bounds, a.spp)
    stats['scene'] = scene_info
    save_render(a.output, linear, stats, config['exposure'])
    print(f'Saved {a.output}; region {stats["render_seconds"]:.3f}s, {a.spp} spp; no denoising')


if __name__ == '__main__':
    main()
