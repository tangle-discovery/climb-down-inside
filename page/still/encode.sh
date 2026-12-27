#!/bin/bash
# encode.sh 'frames/wide-%03d.png' film-wide.webm 1100000 [90] : one crank turn as VP9, two passes, to a size in bytes.
# The page seeks by crank angle, so: a keyframe every ten frames, no hidden or reordered frames. Colours are tagged BT.709
# because a player that guesses would shift them against the still at the moment of the change.
set -e
in=$1; out=$2; bytes=$3; n=${4:-90}; ff=${FFMPEG:-ffmpeg}; fps=19; log=$(mktemp -u)
kbit=$(( bytes * 8 * fps / n / 1000 * 97 / 100 ))
opt="-c:v libvpx-vp9 -b:v ${kbit}k -g 10 -keyint_min 10 -auto-alt-ref 0 -lag-in-frames 0 -row-mt 1 -tile-columns 1 -threads 8 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -an"
vf="scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"
$ff -hide_banner -loglevel error -y -framerate $fps -i "$in" -frames:v $n -vf "$vf" $opt -deadline good -cpu-used 2 -pass 1 -passlogfile $log -f null /dev/null
$ff -hide_banner -loglevel error -y -framerate $fps -i "$in" -frames:v $n -vf "$vf" $opt -deadline good -cpu-used 0 -pass 2 -passlogfile $log "$out"
rm -f $log*; ls -l "$out" | awk '{print $5, "bytes", $NF}'
