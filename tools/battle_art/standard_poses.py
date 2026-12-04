"""Standard-card figures (mockup, tools/honours/card6.py "S2 Field plate v2"): a player troop's own low-poly model
(data/deck/recruit_models.json) alone in an action pose, on a clear background with a soft ground shadow (a shadow
catcher), rendered by render_scene.py in its "transparent" mode. The poses are frames of the models' Attack clip (the
house style's COCK / STRIKE beats, design/models3d/README.md): there is no separate pose library.
    python3 tools/battle_art/standard_poses.py [troop ...]   -> build/battle_art/s/std_<troop>.png (RGBA, 420x420)
Default: every troop in recruit_models.json not rendered yet (--force: all again). Then tools/gen_standard_cards.py
exports them at card size. A busy machine: renders take 2 threads; while build/battle_art/PAUSE exists the batch
waits between troops (another heavy job can run meanwhile)."""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
M = os.path.join(ROOT, "design", "models3d", "out")
WORK = os.path.join(ROOT, "build", "battle_art", "s")
MODELS = json.load(open(os.path.join(ROOT, "data", "deck", "recruit_models.json")))["units"]
# troop -> (clip, frame, turn): frame 7 = wind-up (bow drawn, weapon back), 10 = the strike (lunge, charge)
POSE = {"hoplite": ("Attack", 10, -30), "cretan_archers": ("Attack", 7, -55), "companion": ("Attack", 10, -35)}
UNITS = json.load(open(os.path.join(ROOT, "data", "deck", "recruits.json")))["units"]
DRAW = ("Archers", "Skirmishers", "Artillery", "Siege units")    # caught at the wind-up: bow drawn, sling back, loading
RIDE = ("Light cavalry", "Heavy cavalry")


def pose(rid):
    """A troop's pose: its entry in POSE, else by class (ranged and engines at the wind-up, the rest at the strike)."""
    if rid in POSE:
        return POSE[rid]
    cls = str(UNITS.get(rid, {}).get("cls_name", ""))
    if cls in DRAW:
        return ("Attack", 7, -50)
    return ("Attack", 10, -35 if cls in RIDE else -30)


def job(rid):
    clip, frame, rot = pose(rid)
    return {"units": [{"glb": os.path.join(M, MODELS[rid] + ".glb"), "x": 0, "y": 0, "rot": rot, "action": clip, "frame": frame}],
            "ground": {"c": [0.5, 0.5, 0.5], "c2": [0.45, 0.45, 0.45], "catcher": True},
            "sky": {"horizon": [0.75, 0.78, 0.85], "top": [0.45, 0.55, 0.75]},
            "suns": [{"az": -50, "el": 50, "energy": 3.2, "soft": 8.0, "color": [1.0, 0.96, 0.9]}],
            "ambient": [0.7, 0.72, 0.8, 0.9],
            "cam": {"az": 0, "el": 12, "lens": 50, "fit": 0.84, "fitx": 0.84, "target_z": 0.5},
            "w": 420, "h": 420, "samples": 16, "threads": 2, "transparent": True, "out": os.path.join(WORK, "std_" + rid)}


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    todo = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(MODELS)
    for rid in todo:
        if "--force" not in sys.argv and os.path.exists(os.path.join(WORK, "std_%s.png" % rid)):
            continue
        while os.path.exists(os.path.join(os.path.dirname(WORK), "PAUSE")):
            time.sleep(10)
        p = os.path.join(WORK, "std_%s.json" % rid)
        json.dump(job(rid), open(p, "w"))
        t = time.time()
        r = subprocess.run([sys.executable, os.path.join(HERE, "render_scene.py"), p], capture_output=True, text=True)
        print(rid, "ok %.0fs" % (time.time() - t) if "DONE" in r.stdout else "FAIL " + (r.stdout + r.stderr)[-1200:], flush=True)
