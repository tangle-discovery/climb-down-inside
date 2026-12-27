cd /tmp/ship-light
cd /tmp/ship-light
cp ../render.py ../kit.py .; python3 - <<'P'
import re
s=open('render.py').read(); k=s.index("SC.render.filepath = str(Path(A.out)"); s=s[:k]+"\nimport os\nexec(compile(open(os.environ['JOB']).read(),os.environ['JOB'],'exec'))\n"
s=re.sub(r"^CUT_Y = .*$","CUT_Y = -4.0",s,flags=re.M); open('render_in.py','w').write(s)
P
JOB=j_in.py blender -b -P render_in.py -- --state ../state.json --glb ../engine.glb --layout ../layout.json --person ../person.glb --device OPTIX --out x.exr > j_in.log 2>&1; grep "^LI\|Error\|line " j_in.log | tail -30
mv ../li_model.bin model.bin; blender -b -P j_ao.py -- model.bin > j_ao.log 2>&1; grep "^LI\|Error\|line " j_ao.log | grep -v bake | tail -30; cp model.bin ../li_model.bin
