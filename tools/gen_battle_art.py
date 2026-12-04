"""Battle-shot art for honours cards: each troop caught mid-battle against an enemy of its own age (a clash line, many
soldiers, volleys in the air, fires and smoke, a detailed backdrop). The base card keeps its portrait; every finish
card (Bronze Honour and up) wears this art on the art-first face (scripts/deck/card_face.gd).

    python3 tools/gen_battle_art.py [troop ...]          render + post + export (default: every troop with a recipe)
    python3 tools/gen_battle_art.py --post-only [troop ...]   re-run post and export from existing renders

Pipeline (tools/battle_art/): battles.py holds one recipe per troop and turns it into a render job; render_scene.py
builds and renders it with Blender as a Python module (bpy, Cycles on the CPU; 20-55 s a troop), writing the beauty
pass, a depth pass, the hero cut-out and the smoke sources; post.py adds fog, smoke plumes, weather, grade and
vignette and writes the sky mask. Work files go to build/battle_art/; the game gets, in assets/gen/battleart/:
  <troop>.png       the art, 240x336 (the card at 2x)
  <troop>_cut.png   the hero cut-out at the same size (Full Art break-out, Era Alt Art)
  <troop>_sky.png   the sky mask (Starfield)
  <troop>_alt.png   the Era Alt Art: black-figure pottery made from the cut-out
After a run, `godot --headless --import` makes their .import files."""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BA = os.path.join(HERE, "battle_art")
WORK = os.path.join(ROOT, "build", "battle_art")
OUT = os.path.join(ROOT, "assets", "gen", "battleart")
sys.path.insert(0, BA)
sys.path.insert(0, os.path.join(HERE, "honours"))
W, H = 240, 336


def render(rid):
    import battles
    p = "s/%s_battle.json" % rid
    json.dump(battles.job(rid), open(p, "w"))
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(BA, "render_scene.py"), p], capture_output=True, text=True)
    ok = "DONE" in r.stdout
    print(rid, "render", "ok %.0fs" % (time.time() - t) if ok else "FAIL " + (r.stdout + r.stderr)[-1500:], flush=True)
    return ok


def export(rid):
    from PIL import Image
    import card3 as C
    base = "s/%s_battle" % rid
    art = Image.open(base + "_post.png").convert("RGB")
    C.cover(art, W, H).convert("RGB").save(os.path.join(OUT, rid + ".png"), optimize=True)
    if os.path.exists(base + "_cut.png"):
        cut = Image.open(base + "_cut.png").convert("RGBA")
        C.cover(cut, W, H).save(os.path.join(OUT, rid + "_cut.png"), optimize=True)
        C.black_figure(art, cut).resize((W, H), Image.LANCZOS).save(os.path.join(OUT, rid + "_alt.png"), optimize=True)
    if os.path.exists(base + "_sky.png"):
        C.cover(Image.open(base + "_sky.png").convert("L"), W, H).save(os.path.join(OUT, rid + "_sky.png"), optimize=True)
    print(rid, "export", flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    post_only = "--post-only" in sys.argv
    os.makedirs(os.path.join(WORK, "s"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    os.chdir(WORK)
    import battles
    import post
    for rid in args or list(battles.B):
        if not post_only and not render(rid):
            continue
        post.run(rid, "battle")
        export(rid)


if __name__ == "__main__":
    main()
