"""Walk / Attack clips for machine body types, in the kit's house style (same 20-frame Walk
loop and 22-frame Attack with the cock -> strike -> follow -> recover beats of kit.beats).

A builder makes its geometry with kit primitives, declares bones with k.bone(...), then
calls ONE of the helpers below to attach the animation. Bone names are given without the
part prefix (k.prefix is applied, as for k.bone / k.add). Every helper takes:
    flash   a muzzle-flash bone (glow geometry modelled at full size): scaled 0 except for
            a pop at the shot. Model it at the muzzle, bone head at the muzzle.
    phase   offset of the loop (0..1) so ranks do not move in lockstep.

    wheeled_gun(k, carriage, barrel, wheels, radius, recoil=0.08, flash=None)
        Field gun / cannon / howitzer. Walk: rolled forward (wheels turn whole turns per
        loop, carriage rocks). Attack: elevate, fire (barrel slams back along its axis, the
        carriage kicks back and noses up, wheels roll back), slow run-out.
    tank(k, hull, turret=None, gun=None, wheels=(), radius=0.06, recoil=0.07, flash=None)
        Tank / armoured car / APC. Walk: suspension bob and pitch, road wheels turning, turret
        lagging. Attack: turret traverses onto the target, gun elevates, fires (gun recoil,
        hull rocks back on its suspension with a damped wobble).
    hover(k, body, rotors=(), rotor_axis="z", gun=None, bank=1.0, flash=None)
        Helicopter / drone / hovering craft. Walk: hover bob, nose-down cruise, banking sway,
        rotors spinning. Attack: flare (nose up) and strafe sideways, then dip and fire a
        three-round burst (flash pops, body jolts).
    mech(k, pelvis, torso, legs, arms=(), guns=(), flash=())
        Walker / mech. legs = [(thigh, shin), (thigh, shin)] (left first). Walk: heavy stomp:
        high knee lift, a hard pelvis drop and jolt at each foot strike, torso counter-twist
        with lag. Attack: brace (drop + twist), fire both arm guns (recoil back), torso rocks.

Test bodies (placeholders, one per helper) are registered in kit.VEHICLE_TESTS and built
by factions/l00_kit_tests.py; review them with `python3 review.py kit_tests`.
"""
import math
from mathutils import Vector
import kit
from kit import Pose, beats, env, ease, ease_out, impact, part_anim, solve, ANTIC, IMPACT, FOLLOW

TAU = 2 * math.pi


def _flash(P, b, t, shots=(IMPACT,)):
    if not b:
        return
    s = 0.0
    for t0 in shots:
        s = max(s, env(t, [(0, 0), (t0 - 0.004, 0), (t0 + 0.01, 1.25, ease_out), (t0 + 0.06, 0)]))
    P.scale(b, max(s, 0.0))


def _recoil(t, t0=IMPACT, back=0.025, out=0.42):
    """0 -> 1 snapping back at t0, easing out (run-out) over `out`."""
    return env(t, [(0, 0), (t0 - 0.01, 0), (t0 + back, 1, ease_out), (min(0.98, t0 + out), 0)])


def _wobble(t, t0=IMPACT, rate=38.0, decay=7.0):
    """Damped oscillation after t0 (suspension / airframe settling)."""
    if t < t0:
        return 0.0
    x = t - t0
    return math.exp(-x * decay) * math.sin(x * rate)


def _turns(dist, radius):
    return max(1, round(dist / (TAU * radius)))


def _add(k, d):
    d["prefix"] = k.prefix
    if d.get("flash"):
        for f in ([d["flash"]] if isinstance(d["flash"], str) else d["flash"]):
            k.scaled.add(k.full(f))
    k.parts.append(d)
    return d


# ---- helpers builders call -------------------------------------------------------
def wheeled_gun(k, carriage, barrel, wheels, radius, recoil=0.08, flash=None, phase=0.0, axis=(0, -1, 0)):
    return _add(k, {"kind": "gun", "carriage": carriage, "barrel": barrel, "wheels": list(wheels),
                    "radius": radius, "recoil": recoil, "flash": flash, "phase": phase, "axis": tuple(axis)})


def tank(k, hull, turret=None, gun=None, wheels=(), radius=0.06, recoil=0.07, flash=None, phase=0.0,
         axis=(0, -1, 0)):
    return _add(k, {"kind": "tank", "hull": hull, "turret": turret, "gun": gun, "wheels": list(wheels),
                    "radius": radius, "recoil": recoil, "flash": flash, "phase": phase, "axis": tuple(axis)})


def hover(k, body, rotors=(), rotor_axis="z", gun=None, bank=1.0, flash=None, phase=0.0):
    return _add(k, {"kind": "hover", "body": body, "rotors": list(rotors), "rotor_axis": rotor_axis, "gun": gun,
                    "bank": bank, "flash": flash, "phase": phase})


def mech(k, pelvis, torso, legs, arms=(), guns=(), flash=(), phase=0.0, stride=1.0):
    return _add(k, {"kind": "mech", "pelvis": pelvis, "torso": torso, "legs": [tuple(l) for l in legs],
                    "arms": list(arms), "guns": list(guns), "flash": list(flash), "phase": phase,
                    "stride": stride})


# ---- animations -------------------------------------------------------------------
def _spin(P, bones, axis, deg):
    for b in bones:
        if axis == "x":
            P.R(b, x=deg)
        elif axis == "y":
            P.R(b, y=deg)
        else:
            P.R(b, z=deg)


@part_anim("gun")
def gun_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    turns = _turns(0.9, c["radius"])
    ax = Vector(c["axis"]).normalized()
    if clip == "Walk":  # hauled forward: whole turns of the wheels, carriage rocking on them
        _spin(P, c["wheels"], "x", 360.0 * turns * t)
        P.R(c["carriage"], x=1.2 * math.sin(2 * a), tr=(0, 0, 0.006 * abs(math.sin(2 * a))))
        P.R(c["barrel"], x=-1.5 * math.sin(2 * a - 0.9))
    elif clip == "Attack":
        w, k_ = beats(t)
        r = _recoil(t)
        kick = env(t, [(0, 0), (IMPACT - 0.01, 0), (IMPACT + 0.04, 1, ease_out), (0.8, 0)])
        P.R(c["barrel"], x=-6 * w - 5 * k_ - 4 * kick, tr=tuple(-ax * c["recoil"] * r))
        P.R(c["carriage"], x=-3.5 * kick + 1.2 * w, tr=(0, 0.06 * kick, 0.012 * kick))
        _spin(P, c["wheels"], "x", -math.degrees(0.06 * kick / c["radius"]))
        _flash(P, c["flash"], t)
    else:
        P.R(c["barrel"], x=-0.8 * math.sin(a))
    if clip != "Attack" and c["flash"]:
        P.scale(c["flash"], 0.0)
    return solve(P, c["prefix"])


@part_anim("tank")
def tank_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    ax = Vector(c["axis"]).normalized()
    if clip == "Walk":
        turns = _turns(0.9, c["radius"])
        _spin(P, c["wheels"], "x", 360.0 * turns * t)
        P.R(c["hull"], x=1.0 * math.sin(2 * a) + 0.5 * math.sin(6 * a), y=0.6 * math.sin(a),
            tr=(0, 0, 0.008 * math.sin(4 * a)))
        if c["turret"]:
            P.R(c["turret"], z=2.0 * math.sin(a - 0.8))
        if c["gun"]:
            P.R(c["gun"], x=-1.2 * math.sin(2 * a - 1.1))
    elif clip == "Attack":
        w, k_ = beats(t)
        r = _recoil(t, back=0.02, out=0.35)
        wob = _wobble(t)
        aim = env(t, [(0, 0), (ANTIC, 1), (FOLLOW, 1), (1, 0)])
        if c["turret"]:
            P.R(c["turret"], z=-9 * aim + 2.5 * wob)
        if c["gun"]:
            P.R(c["gun"], x=-5 * aim - 3 * wob, tr=tuple(-ax * c["recoil"] * r))
        P.R(c["hull"], x=-4 * wob - 1.0 * w, tr=(0, 0.02 * _recoil(t, back=0.03, out=0.3), 0.006 * wob))
        _flash(P, c["flash"], t)
    else:
        P.R(c["hull"], tr=(0, 0, 0.002 * math.sin(4 * a)))
        if c["turret"]:
            P.R(c["turret"], z=3 * math.sin(a))
    if clip != "Attack" and c["flash"]:
        P.scale(c["flash"], 0.0)
    return solve(P, c["prefix"])


@part_anim("hover")
def hover_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    bk = c["bank"]
    spin = 360.0 * (12 if clip != "Idle" else 10) * t
    _spin(P, c["rotors"], c["rotor_axis"], spin)
    if clip == "Walk":  # cruise: nose down, bob, banking sway (body lags the sway)
        P.R(c["body"], x=7 + 1.5 * math.sin(2 * a - 0.6), y=5 * bk * math.sin(a - 0.7),
            tr=(0.035 * bk * math.sin(a), 0, 0.03 * math.sin(2 * a)))
    elif clip == "Attack":
        w, k_ = beats(t)
        shots = (IMPACT, IMPACT + 0.07, IMPACT + 0.14)
        jolt = sum(env(t, [(0, 0), (s0 - 0.005, 0), (s0 + 0.012, 1, ease_out), (s0 + 0.06, 0)]) for s0 in shots)
        P.R(c["body"], x=-9 * w + 11 * k_ - 2 * jolt, y=-10 * bk * w + 4 * bk * k_,
            tr=(-0.09 * bk * w - 0.03 * bk * k_, 0.012 * jolt, 0.05 * w - 0.02 * k_))
        if c["gun"]:
            P.R(c["gun"], x=4 * k_, tr=(0, 0.015 * jolt, 0))
        _flash(P, c["flash"], t, shots)
    else:
        P.R(c["body"], x=1.5 * math.sin(a), tr=(0, 0, 0.025 * math.sin(a)))
    if clip != "Attack" and c["flash"]:
        P.scale(c["flash"], 0.0)
    return solve(P, c["prefix"])


@part_anim("mech")
def mech_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    s = math.sin
    (thL, shL), (thR, shR) = c["legs"]
    st = c["stride"]
    if clip == "Walk":  # heavy stomp
        for (th, sh), ph in (((thL, shL), 0.0), ((thR, shR), math.pi)):
            sw, v = s(a + ph), math.cos(a + ph)
            P.R(th, x=-(20 * st * sw + 14 * max(0.0, v) ** 1.4))
            P.R(sh, x=8 + 46 * max(0.0, v) ** 1.6)
        strike = abs(s(a)) ** 6  # both feet planted, the weight lands
        P.R(c["pelvis"], z=4 * s(a), tr=(0, 0, -0.03 * st * abs(s(a)) - 0.025 * strike))
        P.R(c["torso"], x=2 + 4 * strike, z=-6 * s(a - 0.5), y=2 * s(a - 0.4))
        for i, b in enumerate(c["arms"]):
            P.R(b, x=(5 if i else -5) * s(a - 0.9) + 3 * strike)
    elif clip == "Attack":
        w, k_ = beats(t)
        wob = _wobble(t, rate=30, decay=6)
        P.R(c["pelvis"], tr=(0, 0.02 * w, -0.04 * w - 0.02 * k_))
        for th, sh in c["legs"]:
            P.R(th, x=-12 * w - 6 * k_)
            P.R(sh, x=24 * w + 12 * k_)
        P.R(c["torso"], z=-12 * w + 4 * k_, x=-6 * wob - 3 * w)
        for i, b in enumerate(c["arms"]):
            P.R(b, x=-14 * w - 8 * k_ + 10 * _recoil(t, back=0.02, out=0.25))
        for g in c["guns"]:
            P.R(g, tr=(0, 0.05 * _recoil(t, back=0.02, out=0.3), 0))
        for f in c["flash"]:
            _flash(P, f, t)
    else:
        P.R(c["torso"], x=1.0 * s(a), z=2 * s(a - 0.5))
        P.R(c["pelvis"], tr=(0, 0, -0.004 * (0.5 - 0.5 * math.cos(a))))
    if clip != "Attack":
        for f in c["flash"]:
            P.scale(f, 0.0)
    return solve(P, c["prefix"])


# ---- placeholder test bodies (review only) ------------------------------------------
def _glow_flash(k, p, d, name, parent, size=0.08):
    p, d = Vector(p), Vector(d).normalized()
    k.bone(name, p, p + d * 0.05, parent)
    k.leaf(p, d, size * 2.2, size, size * 0.8, "glow_orange", name, mid=0.3)
    k.ico(p + d * size * 0.4, size * 0.7, "glow_gold", name)


def test_field_gun(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("carriage", (0, 0.05, 0.22), (0, -0.15, 0.22), "root")
    k.box((0, 0.05, 0.22), (0.3, 0.25, 0.08), "tunic_green", "carriage")
    k.beam((0, 0.12, 0.2), (0, 0.7, 0.03), 0.08, 0.06, "tunic_green", "carriage")      # trail
    k.box((0, -0.06, 0.34), (0.34, 0.03, 0.22), "tunic_green", "carriage")             # shield
    k.bone("barrel", (0, 0.02, 0.3), (0, -0.2, 0.3), "carriage")
    k.cyl((0, 0.14, 0.3), (0, -0.62, 0.32), 0.04, 0.03, 8, "iron_dark", "barrel")
    k.cyl((0, 0.14, 0.3), (0, -0.05, 0.3), 0.06, 0.06, 8, "iron", "barrel")
    _glow_flash(k, (0, -0.64, 0.322), (0, -1, 0.03), "flash", "barrel")
    for sx, nm in ((1, "wheel.L"), (-1, "wheel.R")):
        c = Vector((sx * 0.2, 0.05, 0.2))
        k.bone(nm, c, c + Vector((sx * 0.08, 0, 0)), "carriage")
        k.ring(c, (1, 0, 0), 0.18, 12, (0.1, 0.035, 0.04), "wood_dark", nm)
        for i in range(6):
            o = Vector((0, math.cos(i * math.pi / 3), math.sin(i * math.pi / 3)))
            k.cyl(c, c + o * 0.17, 0.012, 0.01, 4, "wood", nm)
        k.cyl(c - Vector((0.03, 0, 0)), c + Vector((0.03, 0, 0)), 0.03, 0.03, 6, "iron", nm)
    wheeled_gun(k, "carriage", "barrel", ["wheel.L", "wheel.R"], 0.2, recoil=0.1, flash="flash")
    return k


def test_tank(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("hull", (0, 0, 0.2), (0, -0.2, 0.2), "root")
    k.chamfer((0, 0, 0.24), (0.56, 0.9, 0.16), "tunic_green", "hull", bevel=0.2, taper=(0.92, 0.9))
    wheels = []
    for sx in (-1, 1):
        k.box((sx * 0.3, 0, 0.12), (0.1, 0.94, 0.2), "black", "hull", taper=(1, 0.9))
        for i, y in enumerate((-0.32, -0.11, 0.11, 0.32)):
            nm = f"wheel.{'L' if sx > 0 else 'R'}{i}"
            c = Vector((sx * 0.36, y, 0.08))
            k.bone(nm, c, c + Vector((sx * 0.05, 0, 0)), "hull")
            k.cyl(c - Vector((0.02, 0, 0)), c + Vector((0.02, 0, 0)), 0.07, 0.07, 8, "iron_dark", nm)
            k.box(c + Vector((sx * 0.022, 0, 0)), (0.01, 0.1, 0.025), "iron", nm)
            wheels.append(nm)
    k.bone("turret", (0, 0.04, 0.32), (0, 0.04, 0.45), "hull")
    k.chamfer((0, 0.05, 0.38), (0.36, 0.4, 0.14), "tunic_green", "turret", bevel=0.3, taper=(0.85, 0.85))
    k.bone("gun", (0, -0.14, 0.38), (0, -0.3, 0.38), "turret")
    k.cyl((0, -0.12, 0.38), (0, -0.7, 0.38), 0.025, 0.025, 8, "iron_dark", "gun")
    k.box((0, -0.15, 0.38), (0.12, 0.06, 0.08), "tunic_green", "gun")
    _glow_flash(k, (0, -0.72, 0.38), (0, -1, 0), "flash", "gun", size=0.07)
    tank(k, "hull", "turret", "gun", wheels, radius=0.07, recoil=0.08, flash="flash")
    return k


def test_helicopter(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("body", (0, 0, 0.75), (0, -0.2, 0.75), "root")
    k.chamfer((0, -0.05, 0.72), (0.3, 0.6, 0.3), "tunic_green", "body", bevel=0.35)
    k.chamfer((0, -0.3, 0.74), (0.22, 0.14, 0.18), "glow_cyan", "body", bevel=0.3)       # canopy
    k.beam((0, 0.2, 0.75), (0, 0.85, 0.82), 0.07, 0.07, "tunic_green", "body", taper=(0.6, 0.6))
    for sx in (-1, 1):
        k.beam((sx * 0.14, -0.3, 0.5), (sx * 0.14, 0.25, 0.5), 0.02, 0.02, "black", "body")
        k.cyl((sx * 0.14, -0.05, 0.5), (sx * 0.12, -0.05, 0.6), 0.012, 0.012, 4, "black", "body")
    k.bone("rotor", (0, -0.05, 0.9), (0, -0.05, 1.0), "body")
    k.cyl((0, -0.05, 0.86), (0, -0.05, 0.93), 0.03, 0.03, 6, "iron_dark", "rotor")
    for d in (1, -1):
        k.beam((0, -0.05, 0.93), (d * 0.75, -0.05, 0.94), 0.07, 0.012, "black", "rotor", up=(0, 1, 0))
    k.bone("tail_rotor", (0.05, 0.85, 0.82), (0.12, 0.85, 0.82), "body")
    for d in (1, -1):
        k.beam((0.05, 0.85, 0.82), (0.05, 0.85, 0.82 + d * 0.15), 0.03, 0.01, "black", "tail_rotor", up=(0, 1, 0))
    k.bone("gun", (0, -0.36, 0.58), (0, -0.5, 0.58), "body")
    k.cyl((0, -0.3, 0.58), (0, -0.55, 0.58), 0.02, 0.02, 6, "iron_dark", "gun")
    _glow_flash(k, (0, -0.57, 0.58), (0, -1, 0), "flash", "gun", size=0.05)
    hover(k, "body", ["rotor"], "z", gun="gun", flash="flash")
    k.parts.append({"kind": "hover_tail", "prefix": k.prefix, "rotor": "tail_rotor"})
    return k


@part_anim("hover_tail")
def _tail(c, clip, t):
    P = Pose(c)
    P.R(c["rotor"], x=360.0 * 16 * t)
    return solve(P, c["prefix"])


def test_drone(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("body", (0, 0, 0.6), (0, -0.2, 0.6), "root")
    k.chamfer((0, 0, 0.6), (0.24, 0.3, 0.09), "iron_dark", "body", bevel=0.3)
    k.ico((0, -0.14, 0.56), 0.05, "glow_red", "body")
    rotors = []
    for i, (x, y) in enumerate(((0.22, -0.22), (-0.22, -0.22), (0.22, 0.22), (-0.22, 0.22))):
        k.beam((0, 0, 0.62), (x, y, 0.64), 0.03, 0.025, "iron_dark", "body")
        nm = f"rotor.{i}"
        k.bone(nm, (x, y, 0.66), (x, y, 0.72), "body")
        k.cyl((x, y, 0.62), (x, y, 0.67), 0.025, 0.025, 6, "black", nm)
        k.beam((x - 0.12, y, 0.675), (x + 0.12, y, 0.675), 0.035, 0.006, "black", nm, up=(0, 1, 0))
        rotors.append(nm)
    k.bone("gun", (0, -0.1, 0.52), (0, -0.25, 0.52), "body")
    k.cyl((0, -0.05, 0.52), (0, -0.25, 0.52), 0.015, 0.015, 6, "iron", "gun")
    _glow_flash(k, (0, -0.27, 0.52), (0, -1, 0), "flash", "gun", size=0.04)
    hover(k, "body", rotors, "z", gun="gun", bank=1.4, flash="flash", phase=0.3)
    return k


def test_mech(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("pelvis", (0, 0, 0.62), (0, 0, 0.72), "root")
    k.chamfer((0, 0, 0.64), (0.34, 0.24, 0.12), "iron_dark", "pelvis", bevel=0.25)
    legs = []
    for sx, s_ in ((1, "L"), (-1, "R")):
        hip, knee, ank = Vector((sx * 0.17, 0, 0.62)), Vector((sx * 0.19, -0.1, 0.34)), Vector((sx * 0.19, 0.04, 0.07))
        k.bone("thigh." + s_, hip, knee, "pelvis")
        k.bone("shin." + s_, knee, ank, "thigh." + s_)
        k.beam(hip, knee, 0.1, 0.12, "tunic_green", "thigh." + s_)
        k.ico(knee, 0.07, "iron", "shin." + s_)
        k.beam(knee, ank, 0.09, 0.1, "tunic_green", "shin." + s_)
        k.box(ank + Vector((0, -0.04, -0.035)), (0.14, 0.24, 0.07), "iron_dark", "shin." + s_)
        legs.append(("thigh." + s_, "shin." + s_))
    k.bone("torso", (0, 0, 0.7), (0, 0, 0.95), "pelvis")
    k.chamfer((0, 0, 0.88), (0.46, 0.34, 0.3), "tunic_green", "torso", bevel=0.25, taper=(1.05, 1))
    k.box((0, -0.18, 0.92), (0.2, 0.03, 0.06), "glow_cyan", "torso")
    arms, guns, flashes = [], [], []
    for sx, s_ in ((1, "L"), (-1, "R")):
        sh = Vector((sx * 0.28, 0, 0.92))
        k.bone("arm." + s_, sh, sh + Vector((0, 0, -0.1)), "torso")
        k.chamfer(sh, (0.12, 0.16, 0.12), "iron_dark", "arm." + s_, bevel=0.3)
        k.beam(sh, sh + Vector((0.02 * sx, -0.06, -0.18)), 0.08, 0.08, "tunic_green", "arm." + s_)
        g0 = sh + Vector((0.02 * sx, -0.06, -0.2))
        k.bone("gun." + s_, g0, g0 + Vector((0, -0.1, 0)), "arm." + s_)
        k.box(g0 + Vector((0, -0.06, 0)), (0.1, 0.24, 0.1), "iron_dark", "gun." + s_)
        k.cyl(g0 + Vector((0, -0.18, 0)), g0 + Vector((0, -0.36, 0)), 0.025, 0.025, 6, "iron", "gun." + s_)
        _glow_flash(k, g0 + Vector((0, -0.38, 0)), (0, -1, 0), "flash." + s_, "gun." + s_, size=0.05)
        arms.append("arm." + s_)
        guns.append("gun." + s_)
        flashes.append("flash." + s_)
    mech(k, "pelvis", "torso", legs, arms, guns, flashes)
    return k


kit.BUILDERS.update({"test_field_gun": test_field_gun, "test_tank": test_tank, "test_helicopter": test_helicopter,
                     "test_drone": test_drone, "test_mech": test_mech})
kit.VEHICLE_TESTS = {
    "test_field_gun": {"role": "Wheeled gun (placeholder)", "type": "test_field_gun"},
    "test_tank": {"role": "Tank (placeholder)", "type": "test_tank"},
    "test_helicopter": {"role": "Helicopter (placeholder)", "type": "test_helicopter"},
    "test_drone": {"role": "Drone (placeholder)", "type": "test_drone"},
    "test_mech": {"role": "Mech (placeholder)", "type": "test_mech"},
}
