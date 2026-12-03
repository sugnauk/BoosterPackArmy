# Low-poly 3D army units

Low-poly 3D models for each faction's units, generated procedurally in Blender. Each `out/<faction>/<unit>.glb` holds one
unit: a mesh skinned to a simple rig, with three animation clips (`Idle`, `Walk`, `Attack`) on NLA tracks. All units
share one palette texture.

This folder sits under `design/`, which Godot ignores (`.gdignore`), so nothing here is imported into the game yet.

## Layout
- `kit.py`: shared parts (bodies, helmets, weapons, shields, horses, chariots, elephants), poses, boss extras and
  procedural animation.
- `build.py`: builds factions into `out/`.
- `factions/lNN_<id>.py`: one design file per level.
- `out/<faction>/`: the unit `.glb` files, `_info.json`, and preview renders (`_lineup`, `_walk`, `_attack`).
- `ref/`: the sprite sheets and rosters used as design references.
- `viewer.html`: browser viewer for every unit and clip.

## Build
```
blender -b --factory-startup --python build.py -- <faction-id | L10 | age1 | all> [--no-render]
python make_viewer.py
```

## View
Serve this folder over http (`python -m http.server 8765`), then open `http://localhost:8765/viewer.html`.

## Status
Age I (levels 1–12) is done. Ages II–IX are in progress.
