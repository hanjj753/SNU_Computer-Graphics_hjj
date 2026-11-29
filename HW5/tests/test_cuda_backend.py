"""Small CUDA parity tests. No high-resolution / high-spp rendering."""

import sys
import unittest
from pathlib import Path

import numpy as np
from numba import set_num_threads

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from cli import make_parser
from cuda_backend import _check_bvh, _cuda_compile_context, render_cuda, require_cuda, upload_scene
from sampling import normalize, sample_seed
from scene import load_scene
from tracer import RenderOptions, render, trace_path
from bvh import intersect


def has_gpu():
    try:
        from numba import cuda
        return cuda.is_available() and not cuda.config.ENABLE_CUDASIM
    except Exception:
        return False


class BackendSelectionTests(unittest.TestCase):
    def test_cpu_remains_default_and_cuda_is_explicit(self):
        parser = make_parser()
        self.assertEqual(parser.parse_args(["render"]).device, "cpu")
        args = parser.parse_args(["render", "--device", "cuda", "--cuda-precision", "float64"])
        self.assertEqual((args.device, args.cuda_precision), ("cuda", "float64"))

    def test_invalid_bvh_is_rejected_before_gpu_memory_access(self):
        with self.assertRaises(ValueError):
            _check_bvh(np.array([[0, 0, 0, 0]], dtype=np.int32))
        self.assertEqual(_check_bvh(np.array([[-1, -1, 0, 1]], dtype=np.int32)), 1)


@unittest.skipUnless(has_gpu(), "Requires a real NVIDIA GPU and working numba-cuda runtime")
class CudaParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_num_threads(2)
        cls.cuda = require_cuda()
        cls.scene, cls.config, _ = load_scene()
        from cuda_kernels import build_kernels
        cls.build_kernels = staticmethod(build_kernels)

    def gpu_trace(self, scene, origins, directions, flags, depth=8, diffuse=0, light_samples=4):
        count = len(origins)
        seeds = np.array([sample_seed(0, i, 2026) for i in range(count)], dtype=np.uint32)
        colors = self.cuda.to_device(np.zeros((count, 3), dtype=np.float64))
        counters = self.cuda.to_device(np.zeros((count, 2), dtype=np.int64))
        kernel = self.build_kernels("float64")[1]
        with _cuda_compile_context():
            kernel[(count + 31) // 32, 32](upload_scene(scene, "float64"), self.cuda.to_device(flags),
                                           self.cuda.to_device(np.asarray(origins, dtype=np.float64)),
                                           self.cuda.to_device(np.asarray(directions, dtype=np.float64)),
                                           self.cuda.to_device(seeds), depth, diffuse, light_samples,
                                           colors, counters)
            self.cuda.synchronize()
        reference = np.array([trace_path(tuple(o), tuple(d), scene, flags, depth, diffuse,
                                         light_samples, seed)[0]
                              for o, d, seed in zip(origins, directions, seeds)])
        np.testing.assert_allclose(colors.copy_to_host(), reference, rtol=2e-8, atol=2e-9)
        return colors.copy_to_host()

    def test_fp64_small_full_scene_matches_cpu_and_variance(self):
        options = RenderOptions(width=16, height=12, spp=4, max_depth=24, diffuse_bounces=6)
        cpu_aovs, gpu_aovs = {}, {}
        cpu, _ = render(self.scene, self.config, options, pass_spp=2, aovs=cpu_aovs)
        gpu, stats = render_cuda(self.scene, self.config, options, pass_spp=2,
                                  aovs=gpu_aovs, precision="float64")
        np.testing.assert_allclose(gpu, cpu, rtol=2e-7, atol=2e-8)
        np.testing.assert_allclose(gpu_aovs["variance"], cpu_aovs["variance"], rtol=2e-6, atol=2e-8)
        self.assertEqual(stats["device"], "cuda")
        self.assertEqual(stats["path_precision"], "float64")

    def test_fp32_batch_and_tile_sizes_do_not_change_samples(self):
        options = RenderOptions(width=16, height=12, spp=4, max_depth=12, diffuse_bounces=3)
        a, sa = render_cuda(self.scene, self.config, options, pass_spp=4,
                             tile_pixels=16384, precision="float32")
        b, sb = render_cuda(self.scene, self.config, options, pass_spp=1,
                             tile_pixels=17, samples_per_launch=1, threads_per_block=32,
                             precision="float32")
        np.testing.assert_array_equal(a, b)
        self.assertEqual(sa["rays"], sb["rays"])
        cpu, _ = render(self.scene, self.config, options)
        self.assertTrue(np.isfinite(a).all())
        self.assertGreater(a.max(), 0.)
        self.assertLess(np.sqrt(np.mean((a - cpu) ** 2)), .015)
        self.assertLess(np.percentile(np.abs(a - cpu), 95), .002)

    def test_intersection_bvh_and_bruteforce_match(self):
        rng = np.random.default_rng(19)
        origins = rng.uniform([-1., -.5, -4.], [4., 4., 6.], (96, 3))
        directions = np.array([normalize(tuple(v)) for v in rng.normal(size=(96, 3))])
        device_scene = upload_scene(self.scene, "float64")
        do, dd = self.cuda.to_device(origins), self.cuda.to_device(directions)
        hits = self.cuda.to_device(np.full(96, -1, dtype=np.int32))
        values = self.cuda.to_device(np.zeros((96, 4), dtype=np.float64))
        kernel = self.build_kernels("float64")[2]
        results = []
        for accelerated in (False, True):
            with _cuda_compile_context():
                kernel[3, 32](device_scene, do, dd, accelerated, hits, values)
                self.cuda.synchronize()
            gh, gv = hits.copy_to_host(), values.copy_to_host()
            results.append((gh, gv))
            for i, (origin, direction) in enumerate(zip(origins, directions)):
                t, hit, u, v, _ = intersect(tuple(origin), tuple(direction), self.scene, accelerated)
                self.assertEqual(gh[i], hit)
                if hit >= 0:
                    np.testing.assert_allclose(gv[i, :3], [t, u, v], rtol=1e-8, atol=1e-9)
        np.testing.assert_array_equal(results[0][0], results[1][0])
        np.testing.assert_allclose(results[0][1][:, :3], results[1][1][:, :3], rtol=1e-9, atol=1e-9)

    def test_reflection_refraction_and_volume_paths_match_cpu(self):
        from test_raytracer import diagnostic_scene, horizontal_quad
        materials = np.zeros((2, 17))
        materials[:, 6], materials[:, 10] = 1., -1.
        materials[0, 3:5] = [1., 10000.]
        materials[1, 5], materials[1, 11:14] = 2., [2., 3., 4.]
        scene = diagnostic_scene(self.scene, [(horizontal_quad(0, 10, True), 0),
                                             (horizontal_quad(2, 10, False), 1)], materials)
        flags = np.array([1, 1, 1, 1, 0, 1, 0, 0, 1], dtype=np.int64)
        origins, directions = np.tile([0., 1., 0.], (64, 1)), np.tile([0., -1., 0.], (64, 1))
        reflected = self.gpu_trace(scene, origins, directions, flags)
        self.assertGreater(reflected.max(), 1.)
        materials = materials.copy()
        materials[0, 3:5] = 0., 24.
        materials[0, 5:7], materials[0, 7:10] = [1., 1.5], [.3, .6, .9]
        scene = diagnostic_scene(self.scene, [(horizontal_quad(0, 10, True), 0),
                                             (horizontal_quad(-.2, 10, False), 0),
                                             (horizontal_quad(-1, 10, True), 1)], materials)
        refracted = self.gpu_trace(scene, origins, directions, flags)
        self.assertGreater(refracted.sum(), 0.)
        self.assertGreater(refracted[:, 0].sum(), refracted[:, 2].sum() * .4)
        materials[0, 6], materials[0, 7:10], materials[0, 15] = 1., 0., 20.
        materials[1, 11:14] = [2., 2., 2.]
        scene = diagnostic_scene(self.scene, [(horizontal_quad(0, 10, True), 0),
                                             (horizontal_quad(-.2, 10, False), 0),
                                             (horizontal_quad(2, 2, False), 1)], materials,
                                 np.array([0., 2., 0., 4., 4., 2., 2., 2.]))
        scattered = self.gpu_trace(scene, origins, directions, flags)
        self.assertGreater(scattered.mean(), .01)


if __name__ == "__main__":
    unittest.main()
