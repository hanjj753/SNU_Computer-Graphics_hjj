"""Short CPU/CUDA timing comparison and an unexecuted high-spp projection.

Uses the current scene and full optical settings. The target is only used for
arithmetic estimates; it is never rendered by this command.
"""

import argparse
import json
import os
import platform
import statistics
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
from numba import get_num_threads

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from cuda_backend import cuda_info, render_cuda
from scene import load_scene
from tracer import RenderOptions, render


def median(values):
    return float(statistics.median(values))


def run(output, repeats=3, timed_budget=75.):
    scene, config, scene_stats = load_scene()
    info = cuda_info()
    options = RenderOptions(width=128, height=96, spp=8, max_depth=24,
                            diffuse_bounces=6, light_samples=4, seed=2026)
    print("Warming CPU and CUDA; compilation is excluded from comparison...", flush=True)
    render(scene, config, RenderOptions(width=8, height=6, spp=1, max_depth=24,
                                       diffuse_bounces=6))
    _, cold = render_cuda(scene, config, options, pass_spp=8, precision="float32")
    print(f"CUDA JIT {cold['warmup_seconds']:.3f}s; small probe {cold['render_seconds']:.3f}s", flush=True)
    # Keep individual runs short even on a slow or busy GPU. The normal case
    # benchmarks the target resolution with just 8 and 16 spp.
    projected_probe = cold["render_seconds"] * (640 * 480) / (128 * 96)
    width, height = (640, 480) if projected_probe <= 12. else (320, 240)
    options = RenderOptions(width=width, height=height, spp=8, max_depth=24,
                            diffuse_bounces=6, light_samples=4, seed=2026)
    print(f"Selected short comparison: {width}x{height}, 8 spp; up to {repeats} alternating repeats", flush=True)
    began = time.perf_counter()
    cases = []
    for spp in (8, 16):
        if spp == 16 and cases:
            previous = cases[-1]
            expected = 2. * repeats * (previous["cpu"]["median_render_seconds"]
                                      + previous["cuda"]["median_render_seconds"])
            if time.perf_counter() - began + expected > timed_budget:
                print("Skipping second sample count to keep the benchmark short.", flush=True)
                break
        options.spp = spp
        records = {"cpu": [], "cuda": []}
        first_images = {}
        for repeat in range(repeats):
            order = ("cpu", "cuda") if repeat % 2 == 0 else ("cuda", "cpu")
            for device in order:
                wall = time.perf_counter()
                if device == "cpu":
                    image, stats = render(scene, config, options, pass_spp=8)
                else:
                    image, stats = render_cuda(scene, config, options, pass_spp=8,
                                                precision="float32")
                if not np.isfinite(image).all():
                    raise RuntimeError(f"{device} produced non-finite radiance")
                record = {"render_seconds": stats["render_seconds"],
                          "call_wall_seconds": time.perf_counter() - wall,
                          "warmup_seconds": stats["warmup_seconds"],
                          "rays": stats["rays"], "triangle_tests": stats["triangle_tests"]}
                if device == "cuda":
                    record.update(host_to_device_seconds=stats["host_to_device_seconds"],
                                  device_to_host_seconds=stats["device_to_host_seconds"])
                records[device].append(record)
                first_images.setdefault(device, image)
                print(f"{width}x{height} {spp} spp {device:4s} repeat {repeat+1}: "
                      f"render={stats['render_seconds']:.4f}s wall={record['call_wall_seconds']:.4f}s", flush=True)
            if time.perf_counter() - began > timed_budget:
                print("Stopping repeats at the short-run time budget.", flush=True)
                break
        summary = {"options": asdict(options)}
        for device in records:
            times = [r["render_seconds"] for r in records[device]]
            summary[device] = {"runs": records[device], "median_render_seconds": median(times),
                               "min_render_seconds": min(times), "max_render_seconds": max(times),
                               "median_call_wall_seconds": median([r["call_wall_seconds"] for r in records[device]])}
        error = np.abs(first_images["cpu"] - first_images["cuda"])
        summary["linear_cpu_gpu_rmse"] = float(np.sqrt(np.mean(error ** 2)))
        summary["linear_cpu_gpu_p95_abs"] = float(np.percentile(error, 95))
        summary["cpu_over_gpu_speedup"] = summary["cpu"]["median_render_seconds"] / summary["cuda"]["median_render_seconds"]
        cases.append(summary)
        if time.perf_counter() - began >= timed_budget:
            break
    target = {"width": 640, "height": 480, "spp": 4096}
    projections = []
    for case in cases:
        opt = case["options"]
        multiplier = (target["width"] * target["height"] * target["spp"]
                      / (opt["width"] * opt["height"] * opt["spp"]))
        projections.append({"source_resolution": [opt["width"], opt["height"]], "source_spp": opt["spp"],
                            "work_multiplier": multiplier,
                            "gpu_render_seconds": case["cuda"]["median_render_seconds"] * multiplier,
                            "cpu_render_seconds": case["cpu"]["median_render_seconds"] * multiplier,
                            "gpu_from_min_seconds": case["cuda"]["min_render_seconds"] * multiplier,
                            "gpu_from_max_seconds": case["cuda"]["max_render_seconds"] * multiplier})
    # Prefer the larger measured sample count; both 16 and 4096 use square-grid
    # stratification. The smaller count also checks approximate linear scaling.
    best = projections[-1]
    setup = (scene_stats["scene_load_seconds"] + cold["warmup_seconds"]
             + max(0., cases[-1]["cuda"]["median_call_wall_seconds"]
                   - cases[-1]["cuda"]["median_render_seconds"]))
    known_path = ROOT / "outputs" / "cornell_pvc_reflection_ss4096.json"
    known_cpu = None
    if known_path.exists():
        known = json.loads(known_path.read_text(encoding="utf-8"))
        target_options = {**asdict(options), **target}
        if known["scene"]["config"] == config and known["options"] == target_options:
            known_cpu = {"render_seconds": known["render_seconds"], "spp": known["options"]["spp"],
                         "source": str(known_path), "threads": known.get("threads")}
    report = {"scope": "Short measured CPU/CUDA renders; target 640x480 4096 spp is an estimate only.",
              "cpu": {"processor": platform.processor(), "logical_processors": os.cpu_count(),
                      "numba_threads": get_num_threads(), "path_precision": "float64"},
              "gpu": info, "gpu_path_precision": "float32", "gpu_accumulation_precision": "float64",
              "scene": scene_stats, "cold_cuda_warmup_seconds": cold["warmup_seconds"],
              "timing": "render_seconds excludes JIT, BVH/load, upload, PNG and denoising; CUDA includes launch/sync",
              "cuda_launch": {key: cold[key] for key in ("threads_per_block", "tile_pixels", "samples_per_launch")},
              "pass_spp": 8, "repeats_requested": repeats, "cases": cases,
              "target": target, "target_was_rendered": False, "projections": projections,
              "preferred_estimate": {**best, "scene_jit_transfer_setup_seconds": setup,
                                     "gpu_with_scene_jit_transfer_seconds": best["gpu_render_seconds"] + setup},
              "existing_measured_cpu_target": known_cpu,
              "limitations": ["CPU FP64 and default CUDA FP32 are production backends with slightly different rounding.",
                              "Windows desktop GPU scheduling, clocks and background load vary.",
                              "Projection assumes roughly constant work per pixel/sample, same scene and options.",
                              "Setup estimate includes scene load, cold kernel JIT and steady transfer/validation; excludes Python and CUDA context startup.",
                              "Progress copies/checkpoint PNG writes are not included in the render-time projection."]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"speedups": [c["cpu_over_gpu_speedup"] for c in cases],
                      "preferred_estimate": report["preferred_estimate"]}, indent=2), flush=True)
    print(f"Saved {output}", flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timed-budget", type=float, default=75.)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs" / "device_benchmark.json")
    args = parser.parse_args()
    if args.repeats < 1 or args.timed_budget <= 0:
        parser.error("repeats and timed-budget must be positive")
    run(args.output, args.repeats, args.timed_budget)
