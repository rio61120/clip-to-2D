# beds.sh [scene...]: Mận in bed, drawn by Blender -> bed/<scene>/*.png
D=$(cd "$(dirname "$0")"; pwd); cd "$D/../../../.."
for w in ${@:-view-drowsy view-sleep view-awake s7 s5 s1}; do
  workspace/clip2d/tools/blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P "$D/acts1.py" -- $w > "$D/bed-$w.log" 2>&1 || { tail -20 "$D/bed-$w.log"; exit 1; }
done
