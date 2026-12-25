"""python render.py <set[,set]> <out_dir> [--preview N] [--fps 12] [--res 1280x720] [--samples 24]

--preview N renders N evenly spaced low-res frames per shot (the animatic / look-dev pass).
Finished frames are skipped, so an interrupted render resumes."""
import argparse
import json
import os
import sys
import time
import bpy
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("sets")
ap.add_argument("out")
ap.add_argument("--preview", type=int, default=0)
ap.add_argument("--fps", type=int, default=12)
ap.add_argument("--res", default="1280x720")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--shot")
ap.add_argument("--threads", type=int, default=0)
ap.add_argument("--reverse", action="store_true")
ap.add_argument("--range", help="a/b: render only frames with index %% b == a")
a = ap.parse_args()

for name in a.sets.split(","):
    t0 = time.time()
    table = shots.SETS[name]()
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = map(int, a.res.split("x"))
    s.cycles.samples = a.samples
    if a.threads:
        s.render.threads_mode, s.render.threads = "FIXED", a.threads
    print(f"[{name}] built in {time.time() - t0:.1f}s", flush=True)
    for shot, (dur, fn) in table.items():
        if a.shot and a.shot != shot:
            continue
        n = round(dur * a.fps)
        frames = range(n) if not a.preview else [int((i + .5) * n / a.preview) for i in range(a.preview)]
        if a.range:
            r0, r1 = map(int, a.range.split("/"))
            frames = [f for f in frames if f % r1 == r0]
        if a.reverse:                                # a second process can work from the end
            frames = list(frames)[::-1]
        d = os.path.join(a.out, shot)
        os.makedirs(d, exist_ok=True)
        t1 = time.time()
        for f in frames:
            path = os.path.join(d, f"{f:04d}.png")
            if os.path.exists(path):
                continue
            shots.MARKS.clear()
            shots.BEAR[0].neutral()
            fn(f / a.fps)
            s.frame_current = f
            s.cycles.seed = f                       # animated noise pattern, as the manual advises
            bpy.context.view_layer.update()
            marks = {}
            for k, p in shots.MARKS.items():
                q = world_to_camera_view(s, s.camera, p) if k != "hit" else p
                marks[k] = [round(q.x, 4), round(q.y, 4), round(q.z, 3)]
            json.dump(marks, open(path[:-3] + "json", "w"))
            s.render.filepath = path[:-4] + ".tmp.png"
            bpy.ops.render.render(write_still=True)
            os.replace(s.render.filepath, path)
        print(f"[{shot}] {len(frames)} frames, {(time.time() - t1) / max(1, len(frames)):.1f}s each", flush=True)
