from pathlib import Path
p=Path(__file__).parent/'render_hw5_comparisons.py'
s=p.read_text(encoding='utf-8').replace("OUT=WORK/'captures_hw5'", "OUT=WORK/'captures_hw5_cup'")
start=s.index('variants=');end=s.index('for name,overrides',start)
s=s[:start]+"variants=[('baseline',{}),('refraction_off',{'refraction':False}),('absorption_off',{'absorption':False})]\n"+s[end:]
s=s.replace('width=320,height=240,spp=512','width=640,height=480,spp=1024')
exec(compile(s,str(p),'exec'))
