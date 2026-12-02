"""Material inheritance and exact pinhole crop projection invariants."""

import copy
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'code'))
sys.path.insert(0, str(ROOT / 'tools'))
from scene import load_scene
from tracer import RenderOptions, camera_buffer, camera_ray
from render_region import region_camera


class MaterialRegionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / 'scene.json').read_text(encoding='utf-8'))

    def test_face_overrides_inherit_box_defaults(self):
        c = copy.deepcopy(self.config)
        for face in ('front','back','right','left','top','bottom'):
            c['materials'].pop('box_' + face, None)
        c['materials']['box_front'] = {'specular': .14, 'exponent': 96.}
        c['materials']['box_right'] = {'color': [.3,.3,.315]}
        c['materials']['box_top'] = {'color': [.1,.2,.3]}
        s, _, info = load_scene(config=c)
        ids = {name:i for i,name in enumerate(info['materials'])}
        np.testing.assert_allclose(s.materials[ids['box_front'],:3], c['materials']['box']['color'])
        np.testing.assert_allclose(s.materials[ids['box_front'],3:5], [.14,96.])
        np.testing.assert_allclose(s.materials[ids['box_right'],:3], [.3,.3,.315])
        np.testing.assert_allclose(s.materials[ids['box_right'],3:5],
                                   [c['materials']['box']['specular'], c['materials']['box']['exponent']])
        np.testing.assert_allclose(s.materials[ids['box_top'],3:5], [.04,24.])
        self.assertEqual(s.materials[ids['box_bottom'],3], 0.)

    def test_region_rays_equal_full_camera_rays(self):
        full = camera_buffer(self.config, RenderOptions(width=640,height=480))
        for bounds in ((187,112,465,180),(298,176,381,373),(209,366,275,404)):
            crop = region_camera(self.config, bounds)
            x0,y0,x1,y1 = bounds
            w,h = x1-x0,y1-y0
            for x,y in ((0,0),(w//2,h//2),(w-1,h-1)):
                a = camera_ray(full,640,480,x0+x,y0+y,.271,.683,.3,.7)
                b = camera_ray(crop,w,h,x,y,.271,.683,.3,.7)
                np.testing.assert_allclose(a,b,rtol=1e-12,atol=1e-12)

    def test_invalid_region_and_thin_lens_are_rejected(self):
        with self.assertRaises(ValueError):
            region_camera(self.config, (0,0,641,480))
        with self.assertRaises(ValueError):
            region_camera(self.config, (10,10,10,20))
        c = copy.deepcopy(self.config)
        c['camera']['aperture'] = .01
        with self.assertRaises(ValueError):
            region_camera(c, (0,0,20,20))

    def test_checkpoint_metadata_and_saved_png_share_camera_response(self):
        from cli import main
        from postprocess import denoise_saved_png
        c = copy.deepcopy(self.config)
        c['display'] = {'contrast':1.35, 'pivot':.4}
        with tempfile.TemporaryDirectory(prefix='hw5-response-test-') as folder:
            path = Path(folder)
            config = path / 'scene.json'
            config.write_text(json.dumps(c), encoding='utf-8')
            output = path / 'response.png'
            with contextlib.redirect_stdout(io.StringIO()):
                status = main(['render','--device','cpu','--width','16','--height','12',
                               '--spp','4','--max-depth','2','--diffuse-bounces','0',
                               '--config',str(config),'--checkpoint','--pass-spp','2',
                               '--quiet','--output',str(output)])
            self.assertEqual(status,0)
            original = np.asarray(Image.open(output))
            np.testing.assert_array_equal(original, np.asarray(Image.open(path/'response_progress.png')))
            meta = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
            self.assertEqual(meta['display'],c['display'])
            filtered = path/'response_filtered.png'
            denoise_saved_png(output,filtered,strength=0.,detail_strength=0.,iterations=1)
            np.testing.assert_array_equal(original,np.asarray(Image.open(filtered)))


if __name__ == '__main__':
    unittest.main()
