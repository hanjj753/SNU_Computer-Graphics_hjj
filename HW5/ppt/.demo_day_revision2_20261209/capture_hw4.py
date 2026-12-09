"""Presentation-only controlled ablations; runtime source files stay untouched."""
from pathlib import Path
import sys, os, importlib.util, json
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'D:\Workspace\Computer Graphics')
OUT=Path(__file__).parent/'captures_hw4'; OUT.mkdir(exist_ok=True)
os.chdir(ROOT/'HW4/code'); sys.path.insert(0,str(Path.cwd()))
import pyglet
Window=pyglet.window.Window
class HiddenWindow(Window):
    def __init__(self,*args,**kwargs):
        kwargs['visible']=False
        super().__init__(*args,**kwargs)
pyglet.window.Window=HiddenWindow
pyglet.app.run=lambda *args,**kwargs: None
import lighting
lighting.SHADOW_SOURCE=lighting.SHADOW_SOURCE.replace(
    'uniform sampler2DArray shadow_map;',
    'uniform bool demo_transmission_off;\nuniform bool demo_shadows_off;\nuniform sampler2DArray shadow_map;')
lighting.SHADOW_SOURCE=lighting.SHADOW_SOURCE.replace(
    'float shadow_visibility(int i, vec3 N) {',
    'float shadow_visibility(int i, vec3 N) {\n if(demo_shadows_off) return 1.0;')
lighting.SHADOW_SOURCE=lighting.SHADOW_SOURCE.replace(
    'vec3 water_transmission(int i) {',
    'vec3 water_transmission(int i) {\n if(demo_transmission_off) return vec3(1.0);')
lighting.SHADOW_SOURCE=lighting.SHADOW_SOURCE.replace(
    'float cup_transmission(int i) {',
    'float cup_transmission(int i) {\n if(demo_transmission_off) return 1.0;')
import shader, water_optics
shader.FRAGMENT_SOURCE=shader.FRAGMENT_SOURCE.replace(
    'vec3 ceiling_indirect(vec3 N, vec3 V, vec3 base_color)',
    'uniform bool demo_indirect_off;\nvec3 ceiling_indirect(vec3 N, vec3 V, vec3 base_color)')
shader.FRAGMENT_SOURCE=shader.FRAGMENT_SOURCE.replace(
    'if (!receive_ceiling_bounce)',
    'if (demo_indirect_off || !receive_ceiling_bounce)')
water_optics.WATER_FRAGMENT=water_optics.WATER_FRAGMENT.replace(
    'uniform float refraction_strength;',
    'uniform bool demo_refraction_off;\nuniform float refraction_strength;')
water_optics.WATER_FRAGMENT=water_optics.WATER_FRAGMENT.replace(
    'vec2 candidate = uv + refraction_strength * offset + plastic_offset;',
    'vec2 candidate = demo_refraction_off ? uv : uv + refraction_strength * offset + plastic_offset;')
spec=importlib.util.spec_from_file_location('demo_hw4',str(Path.cwd()/'main.py'))
app=importlib.util.module_from_spec(spec);sys.modules[spec.name]=app
print('Creating hidden HW4 scene',flush=True);spec.loader.exec_module(app)
app.initial_frame_saved=True
app.hud.draw=lambda: None
app.window.switch_to()
from pyglet.gl import glFinish,glGetError
variants=['baseline','shadows_off','indirect_off','planar_off','refraction_off','transmission_off']
for variant in variants:
    print('Capturing',variant,flush=True)
    app.program['demo_indirect_off']=variant=='indirect_off'
    for program in (app.program, app.water.program):
        if 'demo_shadows_off' in program.uniforms:
            program['demo_shadows_off']=variant=='shadows_off'
        if 'demo_transmission_off' in program.uniforms:
            program['demo_transmission_off']=variant=='transmission_off'
    app.water.program['demo_refraction_off']=variant=='refraction_off'
    app.transparency.optics.refraction_strength=0.0 if variant=='refraction_off' else 1.1
    app.pvc_reflections.enabled=variant!='planar_off'
    app.pvc_reflections.dirty=True
    app.water.environment_dirty=True
    app.on_draw();glFinish()
    app.save_frame(OUT/(variant+'.png'))
    print('Saved',variant,'GL error',glGetError(),flush=True)
(OUT/'capture_conditions.json').write_text(json.dumps({
    'source':'HW4/code/main.py', 'resolution':[960,720], 'exposure':2.4,
    'method':'Hidden window; in-memory shader guards only; original runtime source unchanged',
    'variants':variants,
    'refraction_off':'Disable background UV displacement for cup and water; Fresnel/absorption/frost remain',
    'transmission_off':'Water/cup transmitted-shadow attenuation forced to 1; opaque shadow map unchanged',
    'indirect_off':'ceiling_indirect returns zero, including baked ceiling map contribution',
    'planar_off':'Existing PlanarReflections.enabled toggle (PVC and coated box front)',
},ensure_ascii=False,indent=2),encoding='utf-8')
app.window.close()
