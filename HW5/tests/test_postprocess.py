"""Saved-PNG color fidelity and robust noise estimation; no path rendering."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from image_io import display_image, luminance_contrast
from postprocess import png_noise, png_radiance


class SavedPngTests(unittest.TestCase):
    def test_luminance_contrast_preserves_pivot_and_color_ratios(self):
        rgb = np.array([[[0.,0.,0.],[.02,.04,.03],[.4,.4,.4],[.7,.8,.75]]])
        result = luminance_contrast(rgb, contrast=1.35, pivot=.4)
        np.testing.assert_array_equal(result[0,0], [0.,0.,0.])
        np.testing.assert_allclose(result[0,2], rgb[0,2])
        self.assertTrue((result[0,1] < rgb[0,1]).all())
        self.assertTrue((result[0,3] > rgb[0,3]).all())
        np.testing.assert_allclose(result[0,1]/result[0,1,0], rgb[0,1]/rgb[0,1,0])

    def test_contrast_png_inverse_roundtrip(self):
        rng = np.random.default_rng(219)
        for contrast in (1.2,1.35,1.5):
            # Use colors in the forward transform's gamut. An arbitrary RGB
            # cube includes colors that this luminance curve cannot produce.
            source = rng.uniform(.01, .8, (24,32,3))
            rgb = np.asarray(display_image(source, 2.4, contrast=contrast, pivot=.4))
            linear, jacobian = png_radiance(rgb, 2.4, contrast=contrast, pivot=.4)
            np.testing.assert_array_equal(np.asarray(display_image(linear, 2.4, contrast=contrast, pivot=.4)), rgb)
            self.assertTrue(np.isfinite(jacobian).all())
            self.assertTrue((jacobian > 0).all())

    def test_inverse_display_preserves_every_8bit_value(self):
        rgb = np.repeat(np.arange(256, dtype=np.uint8).reshape(16, 16, 1), 3, axis=2)
        for exposure in (.7, 2.4, 5.):
            linear, jacobian = png_radiance(rgb, exposure)
            np.testing.assert_array_equal(np.asarray(display_image(linear, exposure)), rgb)
            self.assertTrue(np.isfinite(linear).all())
            self.assertTrue((jacobian > 0).all())

    def test_noise_estimate_ignores_linear_shading_and_horizontal_waterline(self):
        height, width = 128, 192
        y, x = np.indices((height, width))
        target = 80. + .2 * x + .15 * y + 25. * (y >= height // 2)
        rgb = np.uint8(np.clip(np.rint(target[:, :, None]
                                      + np.random.default_rng(7).normal(0, 3., (height, width, 3))), 0, 255))
        normals = np.zeros((height, width, 3))
        normals[:, :, 2] = 1.
        sigma, _ = png_noise(rgb, np.ones_like(normals), normals,
                             np.ones((height, width)), np.zeros((height, width), dtype=np.int32))
        np.testing.assert_allclose(sigma[0, 0] * 255., 3., atol=.3)


if __name__ == "__main__":
    unittest.main()
