"""Render the booster-pack scene art with Blender (slow: about an hour on 4 cores). Writes build/pack_art/s/;
tools/gen_packs.py then composites the wrappers from it into assets/gen/packs/.

  python3 tools/gen_pack_scenes.py              everything not yet rendered
  python3 tools/gen_pack_scenes.py age_3 boss   just these scenes (also: plate_N, army_<art>, boss_<art>)
  --force re-renders what exists, --quick renders at quarter quality for layout checks.

Renders:
  <scene>_battle      the full scene for each age, shop pack and the Legend (+ _cut: its lead troop alone)
  bg_<scene>_battle   the same without its lead troop: the back the lead's cut-out stands on
  plate_N             age N's scene with no troops: the backdrop of every army pack of that age
  boss_battle         the burning skyline every boss pack stands on
  army_<art>          an army's lead troop, two of its troops and its flag, on a clear background
  boss_<art>          a boss alone, low angle, fire-lit from below with a hard rim, on a clear background
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "pack_art"))
sys.path.insert(0, os.path.join(HERE, "battle_art"))
import scenes  # noqa: E402
import armies  # noqa: E402

OUT = os.path.join(ROOT, "build", "pack_art")
S_DIR = os.path.join(OUT, "s")
RENDER = os.path.join(HERE, "battle_art", "render_scene.py")


def render(name, job, post_id=None):
    p = os.path.join(S_DIR, name + ".json")
    json.dump(job, open(p, "w"))
    t = time.time()
    r = subprocess.run([sys.executable, RENDER, p], capture_output=True, text=True, cwd=os.path.join(HERE, "battle_art"))
    if "DONE" not in r.stdout:
        print(name, "FAIL", (r.stdout + r.stderr)[-1500:], flush=True)
        return False
    if post_id:
        import battles
        import post
        battles.B[name.rsplit("_battle", 1)[0]] = {"post": scenes.post_recipe(post_id)}
        cwd = os.getcwd()
        os.chdir(OUT)
        try:
            post.run(name.rsplit("_battle", 1)[0], "battle")
        finally:
            os.chdir(cwd)
    print(name, "ok %.0fs" % (time.time() - t), flush=True)
    return True


def todo():
    R = armies.rows()
    jobs = []
    for sid in scenes.AGES + scenes.SHOP:
        jobs.append(("%s_battle" % sid, sid, lambda o, q, sid=sid: scenes.job(sid, o, *((240, 384, 10) if q else (480, 768, 28))), sid))
    for sid in scenes.AGES + scenes.SHOP:
        jobs.append(("bg_%s_battle" % sid, sid,
                     lambda o, q, sid=sid: scenes.job(sid, o, *((240, 384, 10) if q else (480, 768, 28)), plate="lead"), sid))
    for n in range(1, 11):
        sid = "age_%d" % n
        jobs.append(("plate_%d_battle" % n, sid,
                     lambda o, q, sid=sid: scenes.job(sid, o, *((240, 384, 10) if q else (480, 768, 28)), plate=True), sid))
    jobs.append(("boss_battle", "boss", lambda o, q: scenes.job("boss", o, *((240, 384, 10) if q else (480, 768, 32))), "boss"))
    for art, r in sorted(R.items()):
        if r["boss"]:
            jobs.append(("boss_%d" % art, None, lambda o, q, r=r: armies.boss_job(r, o, *((240, 384, 10) if q else (480, 768, 32))), None))
        else:
            def aj(o, q, art=art, r=r):
                field, charge_col = armies.palette(r["dir"])
                flag = armies.flag_image(os.path.join(S_DIR, "flag_%d.png" % art), field, charge_col, armies.charge_for(r["army"]))
                return armies.army_job(art, r, o, flag, *((240, 384, 10) if q else (480, 768, 28)))
            jobs.append(("army_%d" % art, None, aj, None))
    return jobs


def main():
    os.makedirs(S_DIR, exist_ok=True)
    force, quick = "--force" in sys.argv, "--quick" in sys.argv
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    fails = 0
    for name, sid, mk, post_id in todo():
        short = name.replace("_battle", "")
        if want and short not in want and name not in want:
            continue
        if not force and os.path.exists(os.path.join(S_DIR, name + ".png")):
            continue
        if not render(name, mk(os.path.join(S_DIR, name), quick), post_id):
            fails += 1
    print("FAILED %d" % fails if fails else "all rendered")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
