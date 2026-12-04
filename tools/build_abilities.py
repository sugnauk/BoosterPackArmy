#!/usr/bin/env python3
"""Enemy signature abilities: one per unit type, fitting its era, plus every boss's kit and named ultimate.
Writes data/deck/abilities.json (read by scripts/action/ability_book.gd; cast by scripts/action/sim.gd; drawn by
scripts/deck/ability_fx.gd).

Abilities are mostly for show: a cast deals about what the company's ordinary attacks would (a little burst, a stun or
a shove), every hit is capped at a share of the target's health (`cap`, and `gen_cap` for the king), and the field
holds only a few at once. The resolved tables are keyed by unit type, so the player's own units can be given them
later by switching their team on in the sim (BattleSim.abil_teams).

  abilities  id -> {name, kind, fx, cd [min, max], range, dmg (x the caster's attack per hit), cap, ...}
             kinds (how the sim casts it): volley, shell, skip, sweep, line, cone, charge, leap, walk, strike,
                       flyover, aura, cloud, pulse
             fx (how scripts/deck/ability_fx.gd draws it): a recipe name
  units      3D unit type (data/deck/units3d.json key) -> ability, from its age, role and name (the Age of Myth's
             armies by their own name rules first)
  groups     an army's unit ("<army>_<u>", "basic_<era>_<u>") -> ability (when it has no 3D type)
  bosses     boss name -> {abil: [two abilities], ult: ultimate, title: banner text}
  boss_age   age (1-10, the campaign's ages: tools/campaign_stages.py) -> the kit of a boss with no entry of its own
  ages       army (units3d.json faction) -> its age (1-10)

The role and name tables below are keyed by "tech age", the nine ages of the first timeline (1-3 the ancient and
classical, 4 medieval ... 9 the far future): the Age of Myth (age 4) fights with age-3 (legendary) weapons and every
later age is one tech age lower than its number (tech_age()).
Usage: python3 tools/build_abilities.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "abilities.json")


def A(name, kind, fx, cd=(9, 13), rng=170, dmg=0.5, cap=0.1, sfx=(), shake=0.0, tele="", tele_t=0.0, big=False, **kw):
    d = {"name": name, "kind": kind, "fx": fx, "cd": list(cd), "range": rng, "dmg": dmg, "cap": cap,
         "sfx": [list(s) for s in sfx], "shake": shake, "tele": tele, "tele_t": tele_t, "big": big}
    d.update(kw)
    return d


# ------------------------------------------------------------------ the library
# distances in sim px (16 px = one world unit; soldiers stand about 6 px apart), times in seconds
AB = {
    # prehistoric
    "rock_barrage": A("Rock Barrage", "volley", "rocks", n=12, r=28, t=1.0, stagger=0.5, sfx=[["abil_throw", -6]]),
    "spear_hurl": A("Spear Hurl", "volley", "spears", n=10, r=24, t=0.9, stagger=0.4, sfx=[["abil_throw", -6]]),
    "beast_charge": A("Beast Charge", "charge", "beast", rng=150, dmg=1.0, cap=0.12, len=90, w=14, n=6, dur=0.7,
                      knock=10.0, shake=3.0, tele="line", tele_t=0.5, sfx=[["abil_roar", -6], ["abil_stomp", -6, 0.3]]),
    "fire_brand": A("Fire Brand", "cloud", "fire_patch", rng=140, dmg=0.25, cap=0.06, n=4, aoe=22, t=0.9, dur=4.0,
                    sfx=[["abil_throw", -8], ["abil_fire", -6, 0.9]]),
    "shaman_totem": A("Spirit Totem", "aura", "totem", rng=200, dmg=0.0, heal=0.12, r=60, dur=3.0, sfx=[["abil_chant", -6]]),
    "dino_roar": A("Primal Roar", "pulse", "roar", rng=60, dmg=0.4, cap=0.06, r=60, stun=0.5, knock=8.0, shake=4.0,
                   sfx=[["abil_roar", -2]]),
    # ancient and classical
    "arrow_storm": A("Arrow Storm", "volley", "arrows", n=24, r=34, t=1.2, stagger=0.6, tele="circle", tele_t=0.5,
                     sfx=[["abil_bows", -4], ["abil_arrows_land", -6, 1.1]]),
    "fire_arrows": A("Fire Arrows", "volley", "fire_arrows", n=20, r=34, t=1.2, stagger=0.6, tele="circle", tele_t=0.5,
                     sfx=[["abil_bows", -4], ["abil_fire", -8, 1.2]]),
    "pilum_volley": A("Pilum Volley", "volley", "pilum", n=14, r=26, t=0.9, stagger=0.3, sfx=[["abil_throw", -4], ["abil_arrows_land", -6, 0.9]]),
    "javelin_volley": A("Javelin Volley", "volley", "javelins", n=12, r=26, t=0.9, stagger=0.4, sfx=[["abil_throw", -5]]),
    "sling_barrage": A("Sling Barrage", "volley", "sling", n=16, r=30, t=0.8, stagger=0.5, sfx=[["abil_throw", -6]]),
    "testudo": A("Testudo", "aura", "shield_glint", rng=200, dmg=0.0, guard=0.25, r=50, dur=5.0, sfx=[["shield", -2], ["abil_chime", -10, 0.2]]),
    "scythe_run": A("Scythe Run", "charge", "chariot", rng=170, dmg=1.0, cap=0.12, len=100, w=14, n=7, dur=0.6,
                    knock=8.0, shake=3.0, tele="line", tele_t=0.5, sfx=[["abil_gallop", -4], ["abil_clang", -8, 0.3]]),
    "elephant_trample": A("Elephant Trample", "charge", "elephant", rng=150, dmg=1.2, cap=0.14, len=80, w=20, n=6, dur=0.9,
                          knock=14.0, shake=6.0, tele="line", tele_t=0.6, big=True,
                          sfx=[["abil_trumpet", -2], ["abil_stomp", -2, 0.4]]),
    "greek_fire": A("Greek Fire", "cone", "greek_fire", rng=90, dmg=0.35, cap=0.08, len=70, ang=0.6, n=8, dur=0.6,
                    burn=4.0, tele="cone", tele_t=0.4, sfx=[["abil_flame", -4], ["abil_fire", -8, 0.5]]),
    "ballista_bolt": A("Ballista Bolt", "line", "ballista", rng=200, dmg=1.0, cap=0.12, len=200, w=8, n=6, t=0.35,
                       tele="line", tele_t=0.6, sfx=[["abil_twang", -2]]),
    "crossbow_volley": A("Crossbow Volley", "volley", "bolts", n=16, r=22, t=0.55, stagger=0.35, flat=True,
                         sfx=[["abil_twang", -4], ["abil_arrows_land", -8, 0.5]]),
    "siege_stone": A("Siege Stone", "shell", "boulder", rng=220, dmg=1.2, cap=0.14, aoe=30, t=1.8, tele="circle", tele_t=1.0,
                     shake=5.0, big=True, sfx=[["abil_creak", -4], ["abil_impact", -2, 1.8]]),
    "war_drums": A("War Drums", "aura", "drums", rng=200, dmg=0.0, guard=0.15, r=70, dur=4.0, sfx=[["drum", 0], ["drum", -2, 0.25]]),
    "phalanx_push": A("Phalanx Push", "cone", "pike", rng=50, dmg=0.6, cap=0.08, len=40, ang=0.5, n=6, dur=0.3, knock=10.0,
                      sfx=[["abil_clang", -4], ["abil_stomp", -8]]),
    "leap_strike": A("Champion's Leap", "leap", "leap", rng=110, dmg=1.0, cap=0.12, aoe=24, t=0.7, shake=4.0, tele="circle",
                     tele_t=0.4, sfx=[["whoosh", -2], ["abil_stomp", -2, 0.7]]),
    "axe_throw": A("Axe Storm", "volley", "axes", n=10, r=24, t=0.8, stagger=0.4, sfx=[["abil_throw", -4]]),
    "war_cry": A("War Cry", "aura", "war_cry", rng=200, dmg=0.0, guard=0.15, r=45, dur=4.0, sfx=[["abil_shout", -4]]),
    "arcane_bolts": A("Arcane Bolts", "volley", "arcane", n=8, r=24, aoe=10, t=0.9, stagger=0.4, sfx=[["abil_zap", -6]]),
    "lightning_call": A("Call Lightning", "strike", "lightning", rng=180, dmg=0.7, cap=0.1, n=5, r=34, aoe=14, t=0.9, dt=0.2,
                        tele="circle", tele_t=0.6, sfx=[["abil_thunder", -2, 0.9]]),
    "holy_light": A("Healing Light", "aura", "holy", rng=200, dmg=0.0, heal=0.1, r=60, dur=3.0, sfx=[["abil_chime", -4]]),
    "curse_cloud": A("Curse Cloud", "cloud", "curse", rng=150, dmg=0.15, cap=0.05, n=5, aoe=30, t=0.8, dur=5.0, sfx=[["abil_gas", -6]]),
    # medieval
    "longbow_rain": A("Longbow Rain", "volley", "longbow", rng=190, n=30, r=40, t=1.6, stagger=0.8, tele="circle", tele_t=0.6,
                      sfx=[["abil_bows", -2], ["abil_arrows_land", -4, 1.6]]),
    "lance_charge": A("Lance Charge", "charge", "lance", rng=170, dmg=1.1, cap=0.12, len=110, w=12, n=7, dur=0.6, knock=10.0,
                      shake=3.0, tele="line", tele_t=0.5, sfx=[["abil_gallop", -2], ["abil_splinter", -4, 0.4]]),
    "trebuchet_stone": A("Trebuchet Stone", "shell", "boulder", rng=240, dmg=1.3, cap=0.15, aoe=34, t=2.0, tele="circle",
                         tele_t=1.2, shake=6.0, big=True, sfx=[["abil_creak", -2], ["abil_impact", 0, 2.0]]),
    "horse_feint": A("Parthian Feint", "volley", "feint", n=10, r=26, t=0.7, stagger=0.5, flat=True, sfx=[["abil_gallop", -6], ["abil_bows", -6, 0.2]]),
    "berserker_rage": A("Berserker Rage", "aura", "rage", rng=200, dmg=0.0, guard=0.2, r=40, dur=5.0, sfx=[["abil_shout", -2]]),
    "handgonne_volley": A("Handgonne Volley", "cone", "handgonne", rng=130, dmg=0.5, cap=0.08, len=120, ang=0.35, n=8, dur=0.5,
                          sfx=[["abil_musket", -2]]),
    "holy_banner": A("Holy Banner", "aura", "holy_banner", rng=200, dmg=0.0, heal=0.08, guard=0.1, r=70, dur=4.0,
                     sfx=[["abil_chime", -4], ["horn", -10, 0.2]]),
    "snare_traps": A("Snare Traps", "strike", "traps", rng=150, dmg=0.4, cap=0.06, n=4, r=26, aoe=12, t=0.4, dt=0.12, stun=0.6,
                     sfx=[["abil_snap", -4, 0.4]]),
    # gunpowder
    "musket_volley": A("Musket Volley", "volley", "musket", rng=180, n=18, r=26, t=0.25, stagger=0.25, flat=True,
                       sfx=[["abil_musket", 0], ["abil_musket", -4, 0.12]]),
    "cannon_skip": A("Roundshot", "skip", "cannonball", rng=240, dmg=0.9, cap=0.12, n=4, step=32, aoe=12, t=0.5, dt=0.22,
                     tele="line", tele_t=0.5, shake=3.0, sfx=[["abil_cannon", 0], ["abil_thud", -6, 0.5]]),
    "grapeshot": A("Grapeshot", "cone", "grapeshot", rng=110, dmg=0.5, cap=0.08, len=100, ang=0.45, n=10, dur=0.3,
                   tele="cone", tele_t=0.4, shake=3.0, sfx=[["abil_cannon", 0]]),
    "grenadier_lob": A("Grenadiers", "volley", "grenades", n=6, r=24, aoe=14, t=1.0, stagger=0.4, shake=2.0,
                       sfx=[["abil_fuse", -8], ["abil_boom_s", -4, 1.0]]),
    "square_glint": A("Form Square", "aura", "square", rng=200, dmg=0.0, guard=0.2, r=50, dur=5.0, sfx=[["horn", -6], ["shield", -4]]),
    "boarding_hooks": A("Boarding Hooks", "volley", "hooks", rng=110, n=6, r=20, t=0.6, stagger=0.3, pull=10.0,
                        sfx=[["abil_throw", -4], ["abil_clang", -8, 0.6]]),
    "samurai_dash": A("Iaido Dash", "charge", "ink", rng=120, dmg=1.2, cap=0.12, len=80, w=12, n=5, dur=0.25, move=True,
                      sfx=[["abil_slash", -2]]),
    "zulu_horns": A("Horns of the Buffalo", "volley", "horns", rng=140, n=12, r=30, t=0.8, stagger=0.6, sfx=[["abil_shout", -4], ["abil_throw", -6, 0.3]]),
    # industrial and the world wars
    "artillery_barrage": A("Artillery Barrage", "walk", "barrage", rng=260, dmg=0.9, cap=0.12, n=6, step=22, aoe=22, t=1.6,
                           dt=0.3, tele="line", tele_t=1.0, shake=4.0, big=True,
                           sfx=[["abil_whistle", -4, 0.6], ["abil_boom", -2, 1.6]]),
    "call_barrage": A("Call the Guns", "walk", "barrage", rng=260, dmg=0.8, cap=0.12, n=5, step=24, aoe=22, t=2.0, dt=0.3,
                      tele="line", tele_t=1.2, shake=4.0, big=True, flare=True,
                      sfx=[["abil_radio", -6], ["abil_whistle", -4, 1.0], ["abil_boom", -2, 2.0]]),
    "mg_sweep": A("Tracer Sweep", "sweep", "tracers", rng=200, dmg=0.35, cap=0.06, n=12, r=40, dur=1.2, w=8,
                  tele="line", tele_t=0.4, sfx=[["abil_mg", -2]]),
    "gas_cloud": A("Gas Cloud", "cloud", "gas", rng=180, dmg=0.15, cap=0.05, n=6, aoe=34, t=1.0, dur=6.0,
                   sfx=[["abil_gas", -4], ["abil_boom_s", -8, 1.0]]),
    "strafing_run": A("Strafing Run", "flyover", "strafe", rng=260, dmg=0.5, cap=0.08, n=10, len=200, aoe=8, t=1.2, dur=0.9,
                      tele="line", tele_t=0.8, shake=2.0, big=True, sfx=[["abil_plane", -2], ["abil_mg", -4, 1.1]]),
    "tank_shell": A("Tank Shell", "shell", "tank", rng=230, dmg=1.2, cap=0.14, aoe=22, t=0.35, shake=4.0,
                    sfx=[["abil_cannon", 0], ["abil_boom", -4, 0.35]]),
    "flamethrower": A("Flamethrower", "cone", "flame", rng=70, dmg=0.3, cap=0.06, len=60, ang=0.4, n=8, dur=1.0, burn=4.0,
                      tele="cone", tele_t=0.4, sfx=[["abil_flame", -2]]),
    "katyusha": A("Rocket Ripple", "strike", "rockets", rng=280, dmg=0.6, cap=0.1, n=10, r=46, aoe=14, t=1.4, dt=0.12,
                  tele="circle", tele_t=1.0, shake=4.0, big=True, sfx=[["abil_rocket", -2], ["abil_boom", -4, 1.4]]),
    "bombing_run": A("Bombing Run", "flyover", "bomber", rng=280, dmg=0.9, cap=0.12, n=6, len=200, aoe=22, t=1.6, dur=1.0,
                     tele="line", tele_t=1.0, shake=6.0, big=True, sfx=[["abil_plane", 0], ["abil_whistle", -6, 1.2], ["abil_boom", 0, 1.7]]),
    "paratroopers": A("Paratroopers", "strike", "para", rng=260, dmg=0.5, cap=0.08, n=5, r=40, aoe=12, t=3.0, dt=0.3,
                      tele="circle", tele_t=1.6, big=True, sfx=[["abil_plane", -4]]),
    "mortar_salvo": A("Mortar Salvo", "strike", "mortar", rng=240, dmg=0.7, cap=0.1, n=5, r=30, aoe=16, t=1.6, dt=0.25,
                      tele="circle", tele_t=1.0, shake=3.0, sfx=[["abil_thunk", -2], ["abil_whistle", -8, 0.8], ["abil_boom_s", -2, 1.6]]),
    "sniper_shot": A("Sniper Shot", "line", "sniper", rng=240, dmg=1.6, cap=0.18, len=0, w=5, n=1, t=0.7, sfx=[["abil_rifle", 0, 0.7]]),
    "grenade_lob": A("Stick Grenades", "volley", "grenades", n=4, r=18, aoe=14, t=1.0, stagger=0.3, shake=2.0,
                     sfx=[["abil_fuse", -8], ["abil_boom_s", -4, 1.0]]),
    "bayonet_charge": A("Bayonet Charge", "charge", "bayonet", rng=110, dmg=0.9, cap=0.1, len=60, w=12, n=5, dur=0.5, knock=6.0,
                        sfx=[["abil_shout", -4], ["abil_clang", -8, 0.4]]),
    "flak_barrage": A("Flak Barrage", "strike", "flak", rng=240, dmg=0.5, cap=0.08, n=8, r=40, aoe=12, t=0.8, dt=0.1,
                      sfx=[["abil_flak", -2, 0.6]]),
    "satchel_charge": A("Satchel Charge", "shell", "satchel", rng=110, dmg=1.1, cap=0.14, aoe=26, t=1.2, tele="circle", tele_t=0.8,
                        shake=5.0, sfx=[["abil_fuse", -6], ["abil_boom", 0, 1.2]]),
    "handgun_smoke": A("Smoke and Rush", "cloud", "smoke_screen", rng=160, dmg=0.1, cap=0.03, n=3, aoe=30, t=0.8, dur=4.0,
                       sfx=[["abil_gas", -6]]),
    # modern and the Cold War
    "guided_missile": A("Guided Missile", "shell", "missile", rng=280, dmg=1.2, cap=0.14, aoe=24, t=1.4, tele="circle", tele_t=0.9,
                        shake=5.0, big=True, sfx=[["abil_rocket", -2], ["abil_boom", 0, 1.4]]),
    "rpg": A("RPG", "shell", "rpg", rng=200, dmg=1.1, cap=0.13, aoe=18, t=0.5, shake=3.0, sfx=[["abil_rocket", -4], ["abil_boom", -2, 0.5]]),
    "airstrike_napalm": A("Napalm Strike", "flyover", "napalm", rng=280, dmg=0.6, cap=0.1, n=8, len=200, aoe=18, t=1.6, dur=0.8,
                          burn=5.0, tele="line", tele_t=1.0, shake=5.0, big=True, sfx=[["abil_jet", 0], ["abil_fire", -2, 1.7]]),
    "jungle_traps": A("Jungle Traps", "strike", "traps", rng=150, dmg=0.5, cap=0.07, n=4, r=26, aoe=12, t=0.4, dt=0.12, stun=0.6,
                      sfx=[["abil_snap", -4, 0.4]]),
    # the future
    "laser_sweep": A("Laser Sweep", "sweep", "laser", rng=200, dmg=0.4, cap=0.07, n=12, r=34, dur=1.0, w=8, tele="line", tele_t=0.4,
                     sfx=[["abil_laser", -2]]),
    "railgun": A("Railgun", "line", "rail", rng=260, dmg=1.3, cap=0.15, len=260, w=9, n=10, t=1.0, tele="line", tele_t=0.9,
                 shake=4.0, sfx=[["abil_charge", -4], ["abil_rail", 0, 1.0]]),
    "drone_swarm": A("Drone Swarm", "strike", "drones", rng=240, dmg=0.6, cap=0.1, n=6, r=30, aoe=12, t=1.4, dt=0.15,
                     tele="circle", tele_t=0.8, sfx=[["abil_drone", -4], ["abil_boom_s", -4, 1.4]]),
    "emp_pulse": A("EMP Pulse", "pulse", "emp", rng=140, dmg=0.3, cap=0.05, r=60, stun=0.6, at_target=True, shake=2.0,
                   sfx=[["abil_emp", -2]]),
    "hex_shield": A("Hex Shield", "aura", "hex", rng=200, dmg=0.0, guard=0.3, r=45, dur=5.0, sfx=[["abil_shield_up", -4]]),
    "nanite_repair": A("Nanite Repair", "aura", "nanite", rng=200, dmg=0.0, heal=0.1, r=60, dur=3.0, sfx=[["abil_swarm", -6]]),
    "teleport_strike": A("Blink Strike", "charge", "teleport", rng=130, dmg=1.1, cap=0.12, len=90, w=12, n=5, dur=0.15, move=True,
                         sfx=[["abil_blink", -2]]),
    "micro_missiles": A("Micro-Missile Pods", "strike", "micro", rng=230, dmg=0.45, cap=0.08, n=8, r=30, aoe=10, t=1.0, dt=0.08,
                        tele="circle", tele_t=0.6, sfx=[["abil_rocket", -6], ["abil_boom_s", -6, 1.0]]),
    "jump_slam": A("Jump-Jet Slam", "leap", "jump", rng=130, dmg=1.0, cap=0.12, aoe=24, t=0.8, shake=4.0, tele="circle", tele_t=0.5,
                   sfx=[["abil_jet", -6], ["abil_stomp", -2, 0.8]]),
    "acid_spit": A("Acid Spray", "cone", "acid", rng=80, dmg=0.35, cap=0.07, len=60, ang=0.5, n=6, dur=0.5, burn=3.0,
                   sfx=[["abil_spit", -4]]),
    "plasma_slash": A("Plasma Arc", "cone", "plasma", rng=50, dmg=0.7, cap=0.1, len=44, ang=0.8, n=6, dur=0.25, knock=6.0,
                      sfx=[["abil_laser", -6], ["abil_slash", -4]]),
    "solar_beam": A("Solar Beam", "line", "solar", rng=220, dmg=1.0, cap=0.12, len=220, w=10, n=8, t=0.8, tele="line", tele_t=0.7,
                    sfx=[["abil_charge", -6], ["abil_laser", 0, 0.8]]),
    "titan_laser": A("Titan Laser", "sweep", "laser_big", rng=240, dmg=0.6, cap=0.1, n=16, r=50, dur=1.4, w=10, tele="line",
                     tele_t=0.6, shake=4.0, big=True, sfx=[["abil_charge", -6], ["abil_laser", 0, 0.6]]),
    "nanite_swarm": A("Nanite Swarm", "cloud", "nanite_cloud", rng=150, dmg=0.2, cap=0.05, n=5, aoe=28, t=0.8, dur=4.0,
                      sfx=[["abil_swarm", -4]]),
    "resupply": A("Resupply", "aura", "resupply", rng=200, dmg=0.0, heal=0.08, r=60, dur=3.0, sfx=[["abil_chime", -8]]),
    "field_medic": A("Field Medics", "aura", "medic", rng=200, dmg=0.0, heal=0.1, r=60, dur=3.0, sfx=[["abil_chime", -6]]),
    "rally_banner": A("Rally", "aura", "rally", rng=200, dmg=0.0, guard=0.15, r=70, dur=4.0, sfx=[["horn", -6]]),
    # the Age of Myth (drawn with the existing recipes)
    "glamour_veil": A("Glamour Veil", "aura", "holy", rng=200, dmg=0.0, guard=0.25, r=55, dur=5.0, sfx=[["abil_chime", -6]]),
    "thorn_lash": A("Thorn Lash", "strike", "traps", rng=170, dmg=0.55, cap=0.08, n=5, r=28, aoe=12, t=0.5, dt=0.1, stun=0.5,
                    sfx=[["abil_snap", -4, 0.5]]),
    "blink": A("Blink", "charge", "teleport", rng=140, dmg=0.9, cap=0.1, len=90, w=12, n=5, dur=0.15, move=True,
               sfx=[["abil_blink", -2]]),
    "boulder_throw": A("Boulder Throw", "shell", "boulder", rng=230, dmg=1.1, cap=0.13, aoe=26, t=1.4, tele="circle", tele_t=0.9,
                       shake=5.0, sfx=[["abil_throw", -2], ["abil_boom", -2, 1.4]]),
    "ground_slam": A("Ground Slam", "pulse", "kick", rng=60, dmg=0.6, cap=0.08, r=64, stun=0.6, knock=12.0, shake=6.0,
                     sfx=[["abil_stomp", 0]]),
    "fire_breath": A("Fire Breath", "cone", "flame", rng=90, dmg=0.45, cap=0.08, len=80, ang=0.6, n=8, dur=0.7, burn=4.0,
                     sfx=[["abil_roar", -6], ["abil_fire", -2, 0.2]]),
    "wing_buffet": A("Wing Buffet", "pulse", "roar", rng=70, dmg=0.4, cap=0.06, r=70, stun=0.4, knock=14.0, shake=4.0,
                     sfx=[["abil_roar", -4]]),
    "hex_bolt": A("Hex Bolts", "volley", "arcane", n=12, r=26, t=1.0, stagger=0.4, dmg=0.55,
                  sfx=[["abil_chant", -6]]),
    "dark_ward": A("Dark Ward", "aura", "hex", rng=200, dmg=0.0, guard=0.3, r=50, dur=5.0, sfx=[["abil_shield_up", -4]]),
    "rune_ward": A("Rune Ward", "aura", "shield_glint", rng=200, dmg=0.0, guard=0.25, r=50, dur=5.0,
                   sfx=[["abil_chime", -8]]),
    "raise_dead": A("Raise the Fallen", "cloud", "curse", rng=150, dmg=0.25, cap=0.06, n=4, aoe=26, t=0.9, dur=4.0,
                    sfx=[["abil_chant", -4]]),
}

# boss ultimates: bigger, slower, announced with a banner; every hit still capped (the king at gen_cap)
ULT = dict(cd=[999, 999], big=True, ult=True, gen_cap=0.06)
U = {
    "troy_chariots": ("scythe_run", dict(lanes=3, len=150, dmg=1.0, cap=0.12)),
    "myrmidon_wrath": ("leap_strike", dict(aoe=46, dmg=1.0, cap=0.14, shake=8.0)),
    "hidden_archers": ("arrow_storm", dict(n=44, r=70, t=1.6, stagger=1.2, dark=0.35)),
    "this_is_sparta": ("dino_roar", dict(fx="kick", r=90, knock=18.0, stun=0.5, dmg=0.6, cap=0.1, shake=9.0)),
    "blot_out_sun": ("arrow_storm", dict(n=64, r=90, t=1.8, stagger=1.4, dark=0.55)),
    "hammer_anvil": ("lance_charge", dict(lanes=3, len=160)),
    "terracotta_volley": ("crossbow_volley", dict(n=48, r=64, stagger=1.0)),
    "elephant_stampede": ("elephant_trample", dict(lanes=3, len=150, shake=9.0)),
    "pila_testudo": ("pilum_volley", dict(n=40, r=56, stagger=0.8)),
    "fire_on_the_nile": ("greek_fire", dict(len=130, ang=1.0, n=14, burn=6.0)),
    "fire_arrow_storm": ("fire_arrows", dict(n=44, r=70, stagger=1.2, dark=0.3)),
    "excalibur": ("lightning_call", dict(fx="holy_column", n=1, r=0, aoe=56, t=2.2, dmg=1.2, cap=0.14, shake=8.0, dark=0.45)),
    "knights_charge": ("lance_charge", dict(lanes=3, len=160)),
    "divine_light": ("lightning_call", dict(fx="holy_column", n=4, r=60, aoe=30, t=1.8, dt=0.4, dmg=0.8, cap=0.1, dark=0.3)),
    "berserker_fury": ("axe_throw", dict(n=36, r=60, stagger=1.0, fx="axes")),
    "hastings_arrows": ("arrow_storm", dict(n=56, r=80, t=1.7, stagger=1.3, dark=0.4)),
    "lionheart_trebuchets": ("trebuchet_stone", dict(n=3, r=60, dt=0.6, shake=9.0)),
    "sherwood_rain": ("longbow_rain", dict(n=48, r=70, stagger=1.2, dark=0.3)),
    "steppe_storm": ("horse_feint", dict(n=44, r=80, stagger=1.2, dark=0.25)),
    "agincourt": ("longbow_rain", dict(n=70, r=90, stagger=1.4, dark=0.5)),
    "great_guns": ("cannon_skip", dict(lanes=3, n=5)),
    "cannon_and_steel": ("cannon_skip", dict(lanes=2, n=5)),
    "fireships": ("greek_fire", dict(fx="fireship", len=140, ang=0.9, n=14, burn=7.0)),
    "nagashino": ("musket_volley", dict(n=48, r=64, stagger=1.2, ranks=3)),
    "broadside": ("cannon_skip", dict(lanes=4, n=5, shake=8.0)),
    "continental_volley": ("musket_volley", dict(n=44, r=60, stagger=1.0, ranks=3)),
    "grand_battery": ("cannon_skip", dict(lanes=5, n=5, shake=9.0)),
    "trafalgar": ("cannon_skip", dict(lanes=5, n=6, shake=9.0)),
    "hold_the_square": ("musket_volley", dict(n=44, r=60, stagger=1.0, ranks=4)),
    "union_guns": ("artillery_barrage", dict(n=9, step=24, lanes=2)),
    "red_baron": ("strafing_run", dict(lanes=2, n=14, fx="strafe_red")),
    "blitzkrieg": ("bombing_run", dict(lanes=3, n=7, shake=9.0)),
    "finest_hour": ("strafing_run", dict(lanes=3, n=14)),
    "katyusha_storm": ("katyusha", dict(n=28, r=90, dt=0.08, shake=7.0)),
    "d_day": ("artillery_barrage", dict(n=10, step=24, lanes=3, shake=8.0)),
    "massed_artillery": ("artillery_barrage", dict(n=10, step=24, lanes=2)),
    "missile_crisis": ("guided_missile", dict(n=4, r=70, dt=0.4, shake=8.0)),
    "jungle_ambush": ("jungle_traps", dict(n=12, r=70, dt=0.08)),
    "scud_storm": ("guided_missile", dict(n=5, r=80, dt=0.5, burn=5.0, shake=8.0)),
    "solar_lance": ("titan_laser", dict(fx="solar_lance", n=20, r=90, dur=2.0, shake=8.0)),
    # the Age of Myth's five bosses
    "wild_hunt": ("beast_charge", dict(name="The Wild Hunt", lanes=3, len=160, n=8, shake=7.0)),
    "meteor_swarm": ("mortar_salvo", dict(name="Meteor Swarm", n=10, r=80, dt=0.25, burn=5.0, shake=9.0, dark=0.4)),
    "avalanche": ("trebuchet_stone", dict(name="Avalanche", n=5, r=80, dt=0.35, shake=10.0)),
    "inferno": ("airstrike_napalm", dict(name="Inferno", lanes=2, n=10, burn=6.0, shake=8.0, dark=0.3)),
    "shadow_gate": ("curse_cloud", dict(name="The Shadow Gate", n=8, aoe=36, dur=6.0, dark=0.55, shake=5.0)),
}
for uid, (base, over) in U.items():
    d = dict(AB[base])
    d.update(ULT)
    d.update(over)
    d["range"] = max(d["range"], 300)
    AB[uid] = d
AB["nuke"] = A("Nuclear Strike", "strike", "nuke", cd=(999, 999), rng=400, dmg=1.2, cap=0.15, gen_cap=0.06, n=1, r=0, aoe=150, t=3.4,
               tele="circle", tele_t=3.4, shake=12.0, big=True, ult=True, dark=0.6,
               sfx=[["abil_siren", 0], ["abil_nuke", 2, 3.4]])
AB["orbital_strike"] = A("Orbital Strike", "strike", "orbital", cd=(999, 999), rng=400, dmg=1.2, cap=0.15, gen_cap=0.06, n=1, r=0, aoe=80,
                         t=3.0, tele="circle", tele_t=3.0, shake=11.0, big=True, ult=True, dark=0.7,
                         sfx=[["abil_charge", 0], ["abil_orbital", 2, 3.0]])

# ------------------------------------------------------------------ unit types -> ability
# name rules first (first match wins), then the role by tech age (1-9: tech_age())
NAME_RULES = [
    (r"katyusha|rocket", {7: "katyusha", 8: "katyusha"}),
    (r"mortar", "mortar_salvo"),
    (r"sniper|sharpshooter|marksm", "sniper_shot"),
    (r"machine-gun|machine gun|bren", "mg_sweep"),
    (r"anti-aircraft|air defence missile", {7: "flak_barrage", 8: "guided_missile"}),
    (r"air defence", "flak_barrage"),
    (r"anti-tank|anti-armour", "rpg"),
    (r"fighter pilot|squadron|aircraft", "strafing_run"),
    (r"observer", "call_barrage"),
    (r"communications", {8: "airstrike_napalm"}),
    (r"radar|radio|signal|telegraph", {7: "call_barrage"}),
    (r"club|tribesman|bruiser", "rock_barrage"),
    (r"hunters?$", "fire_brand"),
    (r"elephant", "elephant_trample"),
    (r"chariot", "scythe_run"),
    (r"cave bear|bear$", "dino_roar"),
    (r"longbow", "longbow_rain"),
    (r"crossbow", "crossbow_volley"),
    (r"horse archer|mounted archer|mounted bowmen|light horse archer", "horse_feint"),
    (r"archer|bowman|bowmen", "arrow_storm"),
    (r"javelin", "javelin_volley"),
    (r"axe thrower", "axe_throw"),
    (r"sling", "sling_barrage"),
    (r"berserker|highland infantry|eagle|jaguar", "berserker_rage"),
    (r"samurai", "samurai_dash"),
    (r"grenadier", "grenadier_lob"),
    (r"legionar", "testudo"),
    (r"(zulu|impi|young regiment)(?!.*drummer)", "zulu_horns"),
    (r"buccaneer|corsair|boarding|deckhand|pike boarder", "boarding_hooks"),
    (r"barge", "greek_fire"),
    (r"siege engineer", "siege_stone"),
    (r"war wagon", "handgonne_volley"),
    (r"trap", {4: "snare_traps", 8: "jungle_traps"}),
    (r"guerrilla|ambush", "jungle_traps"),
    (r"super-soldier", "jump_slam"),
    (r"sapper|\bengineers?\b", {1: "siege_stone", 7: "satchel_charge"}),
    (r"shaman", "shaman_totem"),
    (r"chaplain|healer|priestess", "holy_light"),
    (r"medic|surgeon", "field_medic"),
    (r"supply|bicycle", "resupply"),
    (r"temporal|paradox|chrono", "teleport_strike"),
    (r"plasma", "plasma_slash"),
    (r"space marine", "railgun"),
    (r"super-soldier|augmented|martian infantry", "jump_slam"),
    (r"hive enforcer|brood|alien", "acid_spit"),
    (r"self-replicating", "nanite_swarm"),
    (r"assembler", "nanite_repair"),
    (r"relay drone", "emp_pulse"),
    (r"drone", "drone_swarm"),
    (r"titan", "titan_laser"),
    (r"sun priest", "solar_beam"),
    (r"gene hound", "beast_charge"),
    (r"shock troops", "hex_shield"),
    (r"battle tank|hover tank", {9: "railgun"}),
    (r"tank|halftrack|carrier|scout car|truck", {7: "tank_shell", 8: "tank_shell", 9: "railgun"}),
]
ROLE = {  # role -> ability per age (1..9); a missing age takes the nearest one below
    "Melee infantry": {1: "war_cry", 2: "javelin_volley", 3: "axe_throw", 4: "war_cry", 6: "bayonet_charge", 8: "grenade_lob", 9: "jump_slam"},
    "Spear infantry": {1: "spear_hurl", 2: "phalanx_push", 3: "spear_hurl", 4: "phalanx_push"},
    "Ranged infantry": {1: "arrow_storm", 5: "longbow_rain", 6: "musket_volley"},
    "Skirmisher": {1: "sling_barrage", 2: "javelin_volley", 4: "javelin_volley", 5: "sling_barrage", 6: "musket_volley", 8: "jungle_traps"},
    "Signal support": {1: "war_drums", 3: "holy_banner", 5: "war_drums", 7: "call_barrage", 9: "emp_pulse"},
    "Command support": {1: "rally_banner", 3: "holy_banner", 5: "rally_banner"},
    "Healing support": {1: "shaman_totem", 2: "holy_light", 6: "field_medic", 9: "nanite_repair"},
    "Logistics support": {1: "resupply"},
    "Shield infantry": {1: "testudo", 5: "square_glint"},
    "Elite infantry": {1: "leap_strike", 5: "samurai_dash", 6: "grenadier_lob", 7: "grenade_lob", 9: "plasma_slash"},
    "Heavy cavalry": {1: "lance_charge"},
    "Light cavalry": {1: "horse_feint", 3: "lance_charge", 6: "bayonet_charge"},
    "Ranged cavalry": {1: "horse_feint"},
    "Scout cavalry": {1: "horse_feint"},
    "Scout": {1: "arrow_storm", 6: "zulu_horns", 7: "call_barrage", 8: "jungle_traps"},
    "Chariot": {1: "scythe_run"},
    "War beast": {1: "dino_roar", 2: "elephant_trample", 9: "beast_charge"},
    "Naval infantry": {1: "greek_fire", 5: "boarding_hooks", 7: "grenade_lob"},
    "Artillery": {1: "siege_stone", 5: "cannon_skip", 7: "artillery_barrage"},
    "Engineer": {1: "siege_stone", 7: "satchel_charge"},
    "Firearms infantry": {1: "arrow_storm", 5: "musket_volley", 7: "grenade_lob", 9: "laser_sweep"},
    "Shock infantry": {1: "berserker_rage", 6: "grenadier_lob", 7: "bayonet_charge", 8: "grenade_lob", 9: "hex_shield"},
    "Machine-gun team": {1: "mg_sweep"},
    "Fast skirmishers": {1: "mg_sweep"},
    "Air defence": {1: "flak_barrage", 8: "guided_missile"},
    "Aircraft": {1: "strafing_run"},
    "Anti-tank team": {1: "rpg"},
    "Anti-armour infantry": {1: "rpg"},
    "Armour": {1: "tank_shell"},
    "Armoured vehicle": {1: "handgonne_volley", 7: "tank_shell", 9: "railgun"},
    "Mechanised infantry": {1: "grenade_lob"},
    "Scout vehicle": {1: "mg_sweep"},
    "Support vehicle": {1: "resupply"},
    "Trap specialist": {1: "snare_traps", 8: "jungle_traps"},
    "Combat drone": {1: "drone_swarm"},
    "Recon drone": {1: "micro_missiles"},
    "Relay drone": {1: "emp_pulse"},
    "Support drone": {1: "nanite_repair"},
    "Combat robot": {1: "micro_missiles"},
    "Heavy combat robot": {1: "titan_laser"},
    "Swarm infantry": {1: "nanite_swarm"},
    "Ranged support": {1: "solar_beam"},
}
# the Age of Myth's armies: their own name rules first (first match wins), before the rules above
MYTH_RULES = [
    (r"thorn|briar", "thorn_lash"),
    (r"piper", "glamour_veil"),
    (r"stag", "lance_charge"),
    (r"bear", "dino_roar"),
    (r"wolf|boar|cat\b|cats|hound|ghoul|familiar", "beast_charge"),
    (r"shaman|drum|horn", "war_drums"),
    (r"fire drake|drake|wyrmling|chimera|magma", "fire_breath"),
    (r"wyvern", "wing_buffet"),
    (r"harpoon|crossbow", "crossbow_volley"),
    (r"hex|warlock", "hex_bolt"),
    (r"necromancer|wraith", "raise_dead"),
    (r"obelisk|rune|warden|ward", "rune_ward"),
    (r"glimmer|battle mage|apprentice|mage|wisp", "arcane_bolts"),
    (r"priest|cultist|fire sprite", "fire_brand"),
    (r"boulder|hill giant|frost giant|giant", "boulder_throw"),
    (r"troll|golem|stone elemental", "ground_slam"),
    (r"water elemental", "wing_buffet"),
    (r"spell-pike|pike|spear", "phalanx_push"),
    (r"archer", "arrow_storm"),
    (r"knight|rider", "lance_charge"),
    (r"guard|skeleton", "testudo"),
    (r"orc|grunt", "berserker_rage"),
]
# the far future's Void Marine Chapter (stage 92): name rules before the far future's roles
VOID_RULES = [
    (r"assault marine", "jump_slam"),
    (r"heavy gunner", "laser_sweep"),
    (r"apothecar", "field_medic"),
    (r"chaplain", "rally_banner"),
    (r"dreadnought", "titan_laser"),
    (r"void marine", "railgun"),
]
MYTH_AGE = 4
VOID_ARMIES = {"void_marine_chapter"}


def tech_age(age):
    """The first timeline's nine ages (the tables here) for a campaign age (1-10)."""
    return age if age < MYTH_AGE else (3 if age == MYTH_AGE else age - 1)


# an army's archetype (data/deck/factions.json "arch") -> ability, by era (for units without a 3D type)
ARCH = {
    "alien": "acid_spit", "ankylo": "dino_roar", "archer": "arrow_storm", "arthropod": "acid_spit", "axe": "axe_throw",
    "bear": "dino_roar", "beastman": "beast_charge", "berserker": "berserker_rage", "bot_fist": "hex_shield",
    "brawler": "war_cry", "cannon": "cannon_skip", "cavalry": "lance_charge", "cave_fist": "rock_barrage",
    "cave_spear": "spear_hurl", "chariot": "scythe_run", "club": "rock_barrage", "crossbow": "crossbow_volley",
    "cyborg": "jump_slam", "cyclops": "siege_stone", "divine": "holy_light", "drone": "drone_swarm",
    "drummer": "war_drums", "elephant": "elephant_trample", "elite": "leap_strike", "flail": "war_cry",
    "gunner": "musket_volley", "heavy_cav": "lance_charge", "horse_archer": "horse_feint", "hound": "beast_charge",
    "hunter": "spear_hurl", "infantry": "war_cry", "jackal": "beast_charge", "knight": "lance_charge",
    "laser": "laser_sweep", "mage": "arcane_bolts", "mammoth": "beast_charge", "monk": "war_cry", "nanite": "nanite_swarm",
    "naval": "boarding_hooks", "oracle": "lightning_call", "pike": "phalanx_push", "plasma": "plasma_slash",
    "raptor": "beast_charge", "relay_drone": "emp_pulse", "rhino": "beast_charge", "robot": "micro_missiles",
    "sabretooth": "beast_charge", "sauropod": "dino_roar", "shaman": "shaman_totem", "shield": "testudo",
    "siege": "siege_stone", "slinger": "sling_barrage", "spear": "spear_hurl", "stego": "dino_roar",
    "supersoldier": "jump_slam", "tank": "railgun", "titan": "titan_laser", "trex": "dino_roar", "trike": "beast_charge",
    "triton": "spear_hurl", "undead": "curse_cloud", "valkyrie": "leap_strike", "wagon": "handgonne_volley",
    "camel": "horse_feint", "standard": "rally_banner",
}
ARCH_ERA = {"prehistoric": {"drummer": "shaman_totem", "brawler": "rock_barrage", "spear": "spear_hurl", "slinger": "rock_barrage",
                            "hunter": "fire_brand"},
            "future": {"drummer": "emp_pulse", "brawler": "hex_shield"},
            "myth": {"drummer": "lightning_call", "archer": "arcane_bolts"}}

# ------------------------------------------------------------------ bosses
BOSSES = {
    "Hector": (["scythe_run", "spear_hurl"], "troy_chariots", "Chariot of Troy"),
    "Achilles": (["leap_strike", "spear_hurl"], "myrmidon_wrath", "Wrath of the Myrmidons"),
    "Sun Tzu": (["arrow_storm", "war_drums"], "hidden_archers", "The Hidden Archers"),
    "Leonidas": (["testudo", "spear_hurl"], "this_is_sparta", "This Is Sparta"),
    "Xerxes I": (["arrow_storm", "war_drums"], "blot_out_sun", "Arrows Blot Out the Sun"),
    "Alexander the Great": (["phalanx_push", "javelin_volley"], "hammer_anvil", "Hammer and Anvil"),
    "Qin Shi Huang": (["crossbow_volley", "war_drums"], "terracotta_volley", "Terracotta Crossbows"),
    "Hannibal Barca": (["elephant_trample", "javelin_volley"], "elephant_stampede", "Elephant Stampede"),
    "Julius Caesar": (["pilum_volley", "testudo"], "pila_testudo", "Testudo and Pila"),
    "Cleopatra": (["greek_fire", "holy_light"], "fire_on_the_nile", "Fire on the Nile"),
    "Mulan": (["fire_arrows", "horse_feint"], "fire_arrow_storm", "Fire Arrows of the Pass"),
    "King Arthur": (["lance_charge", "holy_banner"], "excalibur", "Excalibur"),
    "Lancelot": (["lance_charge", "war_cry"], "knights_charge", "The Knights' Charge"),
    "Charlemagne": (["holy_banner", "lance_charge"], "divine_light", "Light of the Holy Banner"),
    "Ragnar Lothbrok": (["berserker_rage", "axe_throw"], "berserker_fury", "Berserker Fury"),
    "William the Conqueror": (["lance_charge", "arrow_storm"], "hastings_arrows", "The Arrows of Hastings"),
    "Richard the Lionheart": (["trebuchet_stone", "lance_charge"], "lionheart_trebuchets", "Lionheart's Trebuchets"),
    "Robin Hood": (["longbow_rain", "snare_traps"], "sherwood_rain", "Sherwood Arrow Rain"),
    "Genghis Khan": (["horse_feint", "fire_arrows"], "steppe_storm", "Storm of the Steppe"),
    "Henry V": (["longbow_rain", "holy_banner"], "agincourt", "The Longbows of Agincourt"),
    "Henry VIII": (["cannon_skip", "musket_volley"], "great_guns", "The Great Guns"),
    "Hernán Cortés": (["musket_volley", "lance_charge"], "cannon_and_steel", "Cannon and Steel"),
    "Elizabeth I": (["cannon_skip", "musket_volley"], "fireships", "Fireships"),
    "Tokugawa Ieyasu": (["samurai_dash", "musket_volley"], "nagashino", "Volley Fire of Nagashino"),
    "Blackbeard": (["boarding_hooks", "grenadier_lob"], "broadside", "Broadside"),
    "George Washington": (["musket_volley", "rally_banner"], "continental_volley", "Continental Volley"),
    "Napoleon Bonaparte": (["cannon_skip", "grapeshot"], "grand_battery", "The Grand Battery"),
    "Horatio Nelson": (["grapeshot", "boarding_hooks"], "trafalgar", "Broadside of Trafalgar"),
    "Duke of Wellington": (["square_glint", "musket_volley"], "hold_the_square", "Hold the Square"),
    "Abraham Lincoln": (["musket_volley", "cannon_skip"], "union_guns", "The Union Guns"),
    "The Red Baron": (["mg_sweep", "flak_barrage"], "red_baron", "Dogfight Strafe"),
    "Adolf Hitler": (["tank_shell", "mg_sweep"], "blitzkrieg", "Blitzkrieg"),
    "Winston Churchill": (["mg_sweep", "artillery_barrage"], "finest_hour", "Their Finest Hour"),
    "Joseph Stalin": (["tank_shell", "mg_sweep"], "katyusha_storm", "Katyusha Storm"),
    "Dwight D. Eisenhower": (["paratroopers", "tank_shell"], "d_day", "D-Day Bombardment"),
    "Mao Zedong": (["mortar_salvo", "mg_sweep"], "massed_artillery", "Massed Artillery"),
    "Kim Il-sung": (["mortar_salvo", "rpg"], "nuke", "Nuclear Strike"),
    "Fidel Castro": (["jungle_traps", "rpg"], "missile_crisis", "Missile Crisis"),
    "Ho Chi Minh": (["jungle_traps", "mortar_salvo"], "jungle_ambush", "Jungle Ambush"),
    "Saddam Hussein": (["tank_shell", "guided_missile"], "scud_storm", "Scud Storm"),
    "Emperor Sol": (["solar_beam", "hex_shield"], "solar_lance", "Solar Lance"),
    "Omega": (["railgun", "drone_swarm"], "orbital_strike", "Orbital Strike"),
}
BOSSES.update({
    "The Thorn Queen": (["glamour_veil", "thorn_lash"], "wild_hunt", "The Wild Hunt"),
    "Archmage Morvane": (["arcane_bolts", "blink"], "meteor_swarm", "Meteor Swarm"),
    "Hrungnir, the Jotun King": (["boulder_throw", "ground_slam"], "avalanche", "Avalanche"),
    "Ashfang the Elder Dragon": (["fire_breath", "wing_buffet"], "inferno", "Inferno"),
    "The Sorcerer King Malakar": (["hex_bolt", "dark_ward"], "shadow_gate", "The Shadow Gate"),
})
BOSS_AGE = {  # a boss with no entry of its own: by campaign age (1-10)
    1: (["arrow_storm", "war_cry"], "hidden_archers", "Arrow Storm"),
    2: (["javelin_volley", "testudo"], "pila_testudo", "Volley of Pila"),
    3: (["lance_charge", "holy_banner"], "knights_charge", "The Knights' Charge"),
    4: (["arcane_bolts", "lightning_call"], "meteor_swarm", "Meteor Swarm"),
    5: (["longbow_rain", "lance_charge"], "agincourt", "Rain of Longbows"),
    6: (["musket_volley", "cannon_skip"], "great_guns", "The Great Guns"),
    7: (["musket_volley", "grapeshot"], "grand_battery", "The Grand Battery"),
    8: (["mg_sweep", "tank_shell"], "katyusha_storm", "Rocket Storm"),
    9: (["mortar_salvo", "rpg"], "scud_storm", "Missile Storm"),
    10: (["railgun", "drone_swarm"], "solar_lance", "Solar Lance"),
}


def by_age(table, age):
    """The entry for this age (the nearest age at or below it); None when the table starts later."""
    if isinstance(table, str):
        return table
    best = None
    for a in sorted(table):
        if a <= age:
            best = table[a]
    return best


def resolve(age, role, name, army=""):
    """A unit type's ability from its army's campaign age (1-10), roster role and name."""
    low = name.lower()
    own = MYTH_RULES if age == MYTH_AGE else (VOID_RULES if army in VOID_ARMIES else [])
    for pat, ab in own:
        if re.search(pat, low):
            return ab
    age = tech_age(age)
    for pat, ab in NAME_RULES:
        if re.search(pat, low):
            hit = by_age(ab, age)
            if hit:
                return hit
    if role in ROLE:
        return by_age(ROLE[role], age) or by_age(ROLE[role], 9)
    return {1: "war_cry", 5: "musket_volley", 7: "grenade_lob", 9: "laser_sweep"}[max(k for k in (1, 5, 7, 9) if k <= age)]


def main():
    U3 = json.load(open(os.path.join(ROOT, "data", "deck", "units3d.json")))
    F = json.load(open(os.path.join(ROOT, "data", "deck", "factions.json")))
    R = json.load(open(os.path.join(ROOT, "data", "deck", "run.json")))
    ages = {fid: int(v["age"]) for fid, v in U3["factions"].items()}
    units = {}
    for key, v in sorted(U3["units"].items()):
        if v.get("boss"):
            # a boss's own type: the first ability of its kit (by name, else its age's)
            nm = str(v.get("name", "")).lower()
            kit = next((BOSSES[b] for b in BOSSES if b.lower() in nm or nm in b.lower()), None) or BOSS_AGE[min(BOSS_AGE, key=lambda a: abs(a - ages.get(key.split("/")[0], 1)))]
            units[key] = kit[0][0]
            continue
        army = key.split("/")[0]
        units[key] = resolve(ages.get(army, 1), str(v.get("role", "")), str(v.get("name", "")), army)
    groups = {}
    for fid, f in F.items():
        era = f["era"]
        for u, unit in enumerate(f["units"]):
            arch = unit["arch"]
            groups["%s_%d" % (fid, u)] = ARCH_ERA.get(era, {}).get(arch) or ARCH.get(arch, "war_cry")
    for era, L in R["basics"].items():
        for u, b in enumerate(L):
            groups["basic_%s_%d" % (era, u)] = ARCH_ERA.get(era, {}).get(b["arch"]) or ARCH.get(b["arch"], "war_cry")
    bosses = {k: {"abil": v[0], "ult": v[1], "title": "%s: %s" % (k.upper(), v[2].upper())} for k, v in BOSSES.items()}
    boss_age = {str(k): {"abil": v[0], "ult": v[1], "title": v[2].upper()} for k, v in BOSS_AGE.items()}
    for tbl in (units, groups):
        for k, ab in tbl.items():
            assert ab in AB, (k, ab)
    for b in list(bosses.values()) + list(boss_age.values()):
        for ab in b["abil"] + [b["ult"]]:
            assert ab in AB, ab
    out = {"abilities": AB, "units": units, "groups": groups, "bosses": bosses, "boss_age": boss_age,
           "ages": ages,
           "limits": {"casts": 8, "big": 2, "gap": 0.3, "first": [2.0, 6.0], "gen_cap": 0.05, "boss_cd": [7.0, 10.0],
                      "ult_hp": 0.6, "ult_t": 22.0}}
    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True, ensure_ascii=False)
    used = sorted(set(units.values()) | set(groups.values()))
    print("abilities: %d in the library, %d unit types, %d army units, %d bosses; %d used by units" % (
        len(AB), len(units), len(groups), len(bosses), len(used)))


if __name__ == "__main__":
    main()
