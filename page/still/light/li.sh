#!/bin/bash
# li.sh JOB.py [render.py args]: run the painter's scene, then my job in the same Python, instead of the render
j=$1; shift; cd /tmp/ship-light
cp ../render.py ../kit.py . ; python3 - <<'P'
s=open('render.py').read(); k=s.index("SC.render.filepath = str(Path(A.out)"); open('render_li.py','w').write(s[:k]+"\nimport os\nexec(compile(open(os.environ['JOB']).read(),os.environ['JOB'],'exec'))\n")
P
JOB=$j blender -b -P render_li.py -- --state ${STATE:-../state.json} --glb ../engine.glb --layout ../layout.json --person ../person.glb --device OPTIX --out x.exr "$@" > ${j%.py}.log 2>&1
grep -i "error\|Traceback\|^LI\|line " ${j%.py}.log | grep -v INFO | tail -${TAIL:-25}
