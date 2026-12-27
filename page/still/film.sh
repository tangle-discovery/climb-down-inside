#!/bin/bash
# page/still/film.sh OUTDIR [engine.glb] [OPTIX|CUDA|METAL|CPU] : the opening film and still, from engine.json to page/assets.
# One crank turn, 90 frames of 4 degrees from 27 degrees after cylinder 1's top, wide and tall. About 20 minutes a format on one RTX 3090.
# The committed film used finer meshes of the same solids: CAD_FINE=1 python3 cad/build.py --hero hero.glb, and the full person from
# page/still/person.py through PERSON=file.glb.
# To try the road without the hours: N=2 SAMPLES=4 SCALE=0.2 page/still/film.sh /tmp/try      (it overwrites page/assets, so use a copy)
set -e
here=$(cd "$(dirname "$0")"; pwd); mkdir -p "$1/raw"; out=$(realpath "$1"); glb=$(realpath "${2:-$here/../../cad/engine.glb}"); dev=${3:-CPU}
blender=${BLENDER:-blender}; n=${N:-90}; samples=${SAMPLES:-128}; scale=${SCALE:-1}; person=$(realpath "${PERSON:-$here/../assets/person.glb}")
node "$here/state.mjs" 27 > "$out/state.json"
draw() { $blender -b -P "$here/render.py" -- --state "$out/state.json" --glb "$glb" --person "$person" --device $dev --threads ${THREADS:-0} "$@"; }
for k in wide tall; do
  draw --crop slice-$k --samples $samples --scale $scale --film 0:$n:1 --out "$out/raw/$k.png"
  python3 "$here/hold.py" "$out/raw/$k-*.png" "$out"; cp "$out/raw/$k.json" "$out/"
  "$here/encode.sh" "$out/$k-%03d.png" "$out/film-$k.webm" $((1100000 * n / 90)) $n
  draw --crop slice-$k --samples $((samples * 5 / 2)) --scale $(python3 -c "print($scale * 1.5)") --film 0:1:1 --out "$out/raw/front$k.png"; cp "$out/raw/front$k-000.png" "$out/front-$k.png"
done
python3 "$here/pack.py" "$out"
