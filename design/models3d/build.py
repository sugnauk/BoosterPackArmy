"""
Build faction models.

    python3 build.py <target> [...] [--no-render]          (Blender as a Python module: `import bpy`)
    blender -b --factory-startup --python build.py -- <target> [...] [--no-render]

target: a faction id (e.g. spartan_army), a level (L10), an age (age1), "player" (the player's own troops in
player/*.py: player_age1 ...) or "all".
Each faction file in factions/ defines FACTION = {"id", "level", "age", "name",
"style": {...}, "units": {unit_id: {...}}} and may define PALETTE_EXTRA /
SHADE_EXTRA dicts and register gear, helmets or poses through kit.

Shared part modules in parts/*.py are loaded first (they register gear, helmets,
poses, attacks, builders and part animations through kit's registries).

Output per faction in out/<id>/: <unit>.glb (rig + Idle/Walk/Attack clips),
_lineup.jpg (rest pose), _walk.jpg, _attack.jpg (key poses of the clips), _info.json.
"""
import bpy, glob, importlib.util, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402


def load_parts():
    """Import every parts/<name>.py as parts.<name> (faction files can also do
    `from parts import anim_vehicles`); they register through kit's registries."""
    for path in sorted(glob.glob(os.path.join(HERE, "parts", "*.py"))):
        if os.path.basename(path).startswith("_"):
            continue
        m = importlib.import_module("parts." + os.path.basename(path)[:-3])
        kit.PALETTE.update(getattr(m, "PALETTE_EXTRA", {}))
        kit.SHADE.update(getattr(m, "SHADE_EXTRA", {}))


def load_factions(player=True):
    """The faction modules, then (player=True) the player's own troops in player/*.py (built from kit and parts/
    pieces in the house look of parts/player.py, never an enemy unit recoloured)."""
    load_parts()
    mods = []
    paths = sorted(glob.glob(os.path.join(HERE, "factions", "*.py")))
    if player:
        paths += sorted(glob.glob(os.path.join(HERE, "player", "*.py")))
    for path in paths:
        if os.path.basename(path).startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location("faction_" + os.path.basename(path)[:-3], path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        if not hasattr(m, "FACTION"):
            continue
        kit.PALETTE.update(getattr(m, "PALETTE_EXTRA", {}))
        kit.SHADE.update(getattr(m, "SHADE_EXTRA", {}))
        mods.append(m)
    return mods


def select(mods, targets):
    """Factions matching the targets. The player's troops (FACTION["player"]) answer to "player", "all" and their
    own id only, never to a level or an age (those name the campaign's armies)."""
    out = []
    for m in mods:
        F = m.FACTION
        for t in targets:
            t = t.lower()
            if F.get("player"):
                if t in ("all", "player", F["id"]):
                    out.append(m)
                    break
                continue
            if t == "all" or t == F["id"] or t == f"l{F['level']}" or t == f"age{F['age']}":
                out.append(m)
                break
    return out


def to_jpg(png):
    """Save renders as JPG (smaller in git); keeps the PNG if PIL is missing."""
    try:
        from PIL import Image
    except ImportError:
        return
    Image.open(png).convert("RGB").save(png[:-4] + ".jpg", quality=88)
    os.remove(png)


def render_clip(placed, clip, frame, path):
    sc = bpy.context.scene
    for arm, _ in placed:
        for tr in arm.animation_data.nla_tracks:
            tr.mute = tr.name != clip
    sc.frame_set(frame)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    to_jpg(path)


def build_faction(m, render=True):
    F = m.FACTION
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = kit.palette_materials(kit.make_palette_image())
    odir = os.path.join(kit.OUT, F["id"])
    os.makedirs(odir, exist_ok=True)
    placed, info, x = [], [], 0.0
    for uid, spec in F["units"].items():
        u = {**F.get("style", {}), **spec}
        builder = u.get("build") or kit.BUILDERS[u.get("type", "humanoid")]
        k = builder(u)
        arm, ob = kit.make_unit(uid, k, mats)
        kit.export_glb(arm, ob, os.path.join(odir, uid + ".glb"))
        kit.mute_tracks(arm)
        tris = sum(len(f) - 2 for f in k.f)
        print(f"  {uid}: {tris} tris, {len(k.bones)} bones")
        info.append({"id": uid, "name": u.get("name", uid.replace("_", " ").title()), "tris": tris,
                     "type": u.get("type", "humanoid"), "boss": bool(u.get("boss")), "role": u.get("role", "")})
        half = max(ob.dimensions.x * 0.9, ob.dimensions.y * 0.5, 0.45) * 0.55 + 0.08
        x += half
        arm.location.x = x
        arm.rotation_euler.z = math.radians(-28)
        x += half
        placed.append((arm, uid))
    with open(os.path.join(odir, "_info.json"), "w") as fh:
        meta = {"id": F["id"], "name": F["name"], "level": F["level"], "age": F["age"], "units": info}
        if F.get("player"):
            meta["player"] = True
        json.dump(meta, fh, indent=1)
    if render:
        kit.render_lineup(os.path.join(odir, "_lineup.png"), placed, x)
        to_jpg(os.path.join(odir, "_lineup.png"))
        render_clip(placed, "Walk", kit.WALK_SHOT, os.path.join(odir, "_walk.png"))
        render_clip(placed, "Attack", kit.ATTACK_SHOT, os.path.join(odir, "_attack.png"))


def main():
    # blender -b --python build.py -- args   |   python3 build.py args
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    render = "--no-render" not in argv
    targets = [a for a in argv if not a.startswith("--")] or ["all"]
    if targets == ["props"]:  # the battlefield props (props/build_props.py)
        from props import build_props
        return build_props.main([a for a in argv if a != "props"])
    mods = select(load_factions(), targets)
    if not mods:
        print("No faction matched", targets)
    for m in mods:
        print(f"Building L{m.FACTION['level']} {m.FACTION['id']}")
        build_faction(m, render)


if __name__ == "__main__":
    main()
