"""Preview renders of the player's troops with the faction lineup camera (kit.render_lineup), in rows small enough
to read, optionally next to campaign units for a style check.

    python3 player/_lineup.py <player faction id> [--per 5] [--out DIR] [--only unit,unit] [--res 2400x1000]
    python3 player/_lineup.py --mix faction/unit,faction/unit,... --name NAME [--out DIR]

Writes DIR/<faction>_<n>.jpg (one image per row of --per units; DIR defaults to out/<faction>/) or DIR/NAME.jpg.
Not a game file: build.py makes the models, this only looks at them.
"""
import math, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import kit  # noqa: E402
import build  # noqa: E402


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def render(units, path, res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = kit.palette_materials(kit.make_palette_image())
    placed, x = [], 0.0
    for uid, u in units:
        builder = u.get("build") or kit.BUILDERS[u.get("type", "humanoid")]
        arm, ob = kit.make_unit(uid, builder(u), mats)
        kit.mute_tracks(arm)
        half = max(ob.dimensions.x * 0.9, ob.dimensions.y * 0.5, 0.45) * 0.55 + 0.08
        x += half
        arm.location.x = x
        arm.rotation_euler.z = math.radians(-28)
        x += half
        placed.append((arm, uid))
    kit.render_lineup(path, placed, x, res=res)
    build.to_jpg(path)
    print("wrote", path[:-4] + ".jpg")


def main():
    mods = build.load_factions()
    F = {m.FACTION["id"]: m.FACTION for m in mods}
    res = tuple(int(v) for v in arg("--res", "2400x1000").split("x"))
    if "--mix" in sys.argv:
        units = []
        for key in arg("--mix").split(","):
            fid, uid = key.split("/")
            units.append((uid, {**F[fid].get("style", {}), **F[fid]["units"][uid]}))
        out = arg("--out", os.path.join(kit.OUT, "_player"))
        os.makedirs(out, exist_ok=True)
        render(units, os.path.join(out, arg("--name", "mix") + ".png"), res)
        return
    fid = [a for a in sys.argv[1:] if not a.startswith("--") and sys.argv[sys.argv.index(a) - 1][:2] != "--"][0]
    fac = F[fid]
    only = arg("--only")
    ids = [u for u in fac["units"] if not only or u in only.split(",")]
    per = int(arg("--per", "5"))
    out = arg("--out", os.path.join(kit.OUT, fid))
    os.makedirs(out, exist_ok=True)
    for n in range(0, len(ids), per):
        units = [(u, {**fac.get("style", {}), **fac["units"][u]}) for u in ids[n:n + per]]
        render(units, os.path.join(out, f"{fid}_{n // per + 1}.png"), res)


if __name__ == "__main__":
    main()
