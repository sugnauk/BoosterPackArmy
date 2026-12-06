"""Battle-shot art for honours cards: each troop caught mid-battle against an enemy of its own age (a clash line, many
soldiers, volleys in the air, fires and smoke, a detailed backdrop). The base card keeps its portrait; every finish
card (Bronze Honour and up) wears this art on the art-first face (scripts/deck/card_face.gd).

    python3 tools/gen_battle_art.py [troop ...]          render + post + export (default: every troop with a recipe)
    python3 tools/gen_battle_art.py --army [key ...]     only the army and boss packs' cards (default: all of them)
    python3 tools/gen_battle_art.py --missing ...        skip what is already exported
    python3 tools/gen_battle_art.py --clean ...          delete each shot's work files once it is exported
    python3 tools/gen_battle_art.py --post-only [troop ...]   re-run post and export from existing renders
    python3 tools/gen_battle_art.py --slim                     shrink the alt art and sky masks already exported
    python3 tools/gen_battle_art.py --depth troop ...          export <troop>_z.png from an existing render's depth pass
                                                              (the 3D card mockup, tests/card3d_demo.tscn; no render)

Pipeline (tools/battle_art/): battles.py holds one recipe per troop and turns it into a render job; render_scene.py
builds and renders it with Blender as a Python module (bpy, Cycles on the CPU; 20-55 s a troop), writing the beauty
pass, a depth pass, the hero cut-out and the smoke sources; post.py adds fog, smoke plumes, weather, grade and
vignette and writes the sky mask. Work files go to build/battle_art/; the game gets, in assets/gen/battleart/:
  <troop>.png       the art, 240x336 (the card at 2x)
  <troop>_cut.png   the hero cut-out at the same size (Full Art break-out, Era Alt Art)
  <troop>_sky.png   the sky mask (Starfield)
  <troop>_alt.png   the Era Alt Art: black-figure pottery made from the cut-out
  <troop>_z.png     the depth pass (the 3D card's window)
The cards of the army and boss packs (captured units and bosses, tools/battle_art/auto_battles.py pack_cards) get the
same five files by the model the game shows for them, in assets/gen/battleart/army/<army>/<unit>*.png
(scripts/deck/card_face.gd art_path).
After a run, `godot --headless --import` completes their .import files (lossy WebP, set here)."""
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


def out_base(rid):
    """Where a shot's files go: troops by id in OUT, pack cards ("<army>/<unit>") in OUT/army/<army>/."""
    b = os.path.join(OUT, "army", rid) if "/" in rid else os.path.join(OUT, rid)
    os.makedirs(os.path.dirname(b), exist_ok=True)
    return b


def render(rid):
    import battles
    p = "s/%s_battle.json" % rid
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(battles.job(rid), open(p, "w"))
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(BA, "render_scene.py"), p], capture_output=True, text=True)
    ok = "DONE" in r.stdout
    print(rid, "render", "ok %.0fs" % (time.time() - t) if ok else "FAIL " + (r.stdout + r.stderr)[-1500:], flush=True)
    return ok


# The game imports the art as lossy WebP (quality 0.8): about 15-40 KB a file in the export instead of 20-100 KB.
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=1
compress/lossy_quality=0.8
mipmaps/generate=false
"""


def import_settings(path):
    """A new image gets an .import file asking for lossy compression; `godot --headless --import` fills in the rest."""
    if not os.path.exists(path + ".import"):
        open(path + ".import", "w").write(IMPORT)


def slim_alt(im):
    """The Era Alt Art is flat pottery colour: 48 colours lose nothing you can see and halve the file."""
    from PIL import Image
    return im.convert("RGB").quantize(48, dither=Image.Dither.NONE)


def slim_sky(im):
    """The sky mask only says where the sky is (Starfield): softened and in 16 steps, a quarter of the size."""
    from PIL import ImageFilter
    return im.convert("L").filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: (v // 16) * 17)


def export(rid):
    from PIL import Image
    import card3 as C
    base = "s/%s_battle" % rid
    ob = out_base(rid)
    art = Image.open(base + "_post.png").convert("RGB")
    C.cover(art, W, H).convert("RGB").save(ob + ".png", optimize=True)
    if os.path.exists(base + "_cut.png"):
        cut = Image.open(base + "_cut.png").convert("RGBA")
        C.cover(cut, W, H).save(ob + "_cut.png", optimize=True)
        slim_alt(C.black_figure(art, cut).resize((W, H), Image.LANCZOS)).save(ob + "_alt.png", optimize=True)
    if os.path.exists(base + "_sky.png"):
        slim_sky(C.cover(Image.open(base + "_sky.png").convert("L"), W, H)).save(ob + "_sky.png", optimize=True)
    for k in ("", "_cut", "_alt", "_sky"):
        if os.path.exists(ob + k + ".png"):
            import_settings(ob + k + ".png")
    print(rid, "export", flush=True)


def export_depth(rid):
    """The depth pass (camera distance / maxd, sky 1) as an 8-bit grayscale PNG at the art's size and crop: 0 the
    nearest thing in the shot, 255 the sky. Only the 3D card mockup reads it so far (scripts/deck/card3d/card3d.gd)."""
    from PIL import Image, ImageOps, ImageFilter
    import card3 as C
    src = "s/%s_battle_z.png" % rid
    if not os.path.exists(src):
        print(rid, "no depth pass (render it first)", flush=True)
        return
    z = ImageOps.autocontrast(C.cover(Image.open(src).convert("L"), W, H), cutoff=(0.5, 0))
    # thin near things (arrows in flight, sparks, specks, spear shafts) would stand up as spikes in the card's window:
    # an opening on the near side (max then min, 7 px) drops anything thinner than that into what is behind it
    z = z.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    # the sky is one flat backdrop, and the steps between depths are softened
    z = z.point(lambda v: 255 if v > 200 else v).filter(ImageFilter.GaussianBlur(1.5))
    z.save(out_base(rid) + "_z.png", optimize=True)   # (imported lossless: Godot's default)
    print(rid, "depth", flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    post_only = "--post-only" in sys.argv
    if "--slim" in sys.argv:
        from PIL import Image
        import glob
        for f in glob.glob(os.path.join(OUT, "*_alt.png")):
            if Image.open(f).mode != "P":
                slim_alt(Image.open(f)).save(f, optimize=True)
        for f in glob.glob(os.path.join(OUT, "*_sky.png")):
            if len(Image.open(f).getcolors(256) or range(99)) > 17:   # (not slimmed yet)
                slim_sky(Image.open(f)).save(f, optimize=True)
        return
    os.makedirs(os.path.join(WORK, "s"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    os.chdir(WORK)
    if "--depth" in sys.argv:
        for rid in args:
            export_depth(rid)
        return
    import battles
    import post
    ids = args or (list(battles.ARMY) if "--army" in sys.argv else list(battles.B))
    for rid in ids:
        if "--missing" in sys.argv and os.path.exists(out_base(rid) + "_z.png"):
            continue
        if not post_only and not render(rid):
            continue
        post.run(rid, "battle")
        export(rid)
        export_depth(rid)
        if "--clean" in sys.argv:
            import glob
            for f in glob.glob("s/%s_battle*" % rid):
                os.remove(f)


if __name__ == "__main__":
    main()
