from pathlib import Path
import sys,json,copy,time
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'D:\Workspace\Computer Graphics');WORK=Path(__file__).parent
sys.path.insert(0,str(ROOT/'HW5/code'))
from scene import load_scene
from tracer import RenderOptions
from cuda_backend import render_cuda
from image_io import save_render
OUT=WORK/'captures_hw5';OUT.mkdir(exist_ok=True)
scene,config,scene_stats=load_scene(ROOT/'HW5/code/scene.json')
variants=[('baseline',{}),('indirect_off',{'indirect':False}),('hard_shadow',{'hard_shadows':True}),('reflection_off',{'reflections':False}),('refraction_off',{'refraction':False}),('absorption_off',{'absorption':False}),('textures_off',{'textures':False}),('aa_off',{'antialias':False})]
for name,overrides in variants:
    options=RenderOptions(width=320,height=240,spp=512,max_depth=24,diffuse_bounces=6,light_samples=4,seed=2026,**overrides)
    print('START',name,flush=True)
    linear,stats=render_cuda(scene,config,options,pass_spp=128,precision='float32',tile_pixels=131072,threads_per_block=64)
    stats['scene']=scene_stats;stats['comparison_feature']=name
    save_render(OUT/(name+'.png'),linear,stats,config['exposure'])
    print('DONE',name,round(stats['render_seconds'],3),flush=True)
newconfig=copy.deepcopy(config);newconfig['materials']['plastic']['scattering']=0.0
temp=OUT/'no_scattering_config.json';temp.write_text(json.dumps(newconfig),encoding='utf-8')
variant_scene,variant_config,variant_stats=load_scene(temp)
options=RenderOptions(width=320,height=240,spp=512,max_depth=24,diffuse_bounces=6,light_samples=4,seed=2026)
print('START scattering_off',flush=True)
linear,stats=render_cuda(variant_scene,variant_config,options,pass_spp=128,precision='float32',tile_pixels=131072,threads_per_block=64)
stats['scene']=variant_stats;stats['comparison_feature']='scattering_off'
save_render(OUT/'scattering_off.png',linear,stats,config['exposure'])
print('DONE scattering_off',round(stats['render_seconds'],3),flush=True)
