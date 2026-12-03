#!/usr/bin/env python3
"""Pacing simulation for the Town (data/town/town.json, built by tools/build_town.py).

A simulated player plays sessions (SESSION_H of play, then GAP_H away; offline income is capped like the game's).
While playing they run the deckbuilder: how far a run gets grows with hours played (REACH, an assumed skill curve),
and each run's score follows Progress.finish_deck_run (waves*100 + bosses*250 + kills + 500 for a win, with kills =
the enemy troops of every cleared stage from data/deck/run.json). Score becomes coin (TownRules.coin_from_run).
The town's idle income mirrors TownRules.rates. The player advances an era as soon as its gate boss is beaten and
the milestone is affordable, and otherwise buys the building or upgrade that pays back fastest (when it pays back
within PAYBACK_H play hours).

Prints the play hours (and days) to each era, and the share of coin from idle income. Targets: era 1 inside the first
session (< 1 h), era 12 at about 100 h.
Usage: python3 tools/town_pacing.py [--verbose]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SESSION_H = 1.0     # play per session
GAP_H = 11.0        # away between sessions (offline income capped at offline_cap_h)
DT = 0.05           # simulation step (play hours)
WAVE_MIN = 2.6      # minutes per wave (plan, fight, packs)
RUN_SETUP_MIN = 2.0
PAYBACK_H = 5.0     # buys only what pays back within this many play hours
LAND_USE = 0.6      # share of the grid buildings may cover (roads, paths, room to breathe)
# the furthest stage a run reaches after h play hours (an assumed skill curve: early ages fast, the late game slow)
REACH = [(0, 2), (0.25, 4), (1, 7), (3, 13), (5, 16), (7, 21), (10, 25), (14, 29), (20, 37), (28, 46), (35, 51),
         (45, 56), (55, 62), (65, 69), (75, 76), (82, 80), (90, 90), (97, 96), (105, 100)]


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return json.load(f)


T = load("data/town/town.json")
RUN = load("data/deck/run.json")
CAMP = load("data/deck/campaign.json")
BOSSES = sorted(int(k) for k in CAMP["bosses"])
EC = T["economy"]
TY = T["types"]
ERAS = T["eras"]


def reach(h):
    for (h0, s0), (h1, s1) in zip(REACH, REACH[1:]):
        if h <= h1:
            return s0 + (s1 - s0) * (h - h0) / (h1 - h0)
    return 100


def troops(w):
    E = RUN["enemy_troops"]
    return E["base"] * (1 + E["lin"] * (w - 1)) ** E["pow"]


def run_model(S):
    """Score and minutes of one run that reaches stage S: every boss on the way, and about half the other stages."""
    S = int(S)
    cleared = [w for w in range(1, S + 1) if w in BOSSES or w % 2 == 0]
    bosses = len([w for w in cleared if w in BOSSES])
    score = sum(100 + troops(w) for w in cleared) + 250 * bosses + (500 if S >= 100 else 0)
    minutes = RUN_SETUP_MIN + WAVE_MIN * (len(cleared) + 1)
    return score, minutes


# ------------------------------------------------------------------ the town (mirrors scripts/town/town_rules.gd)
class Town:
    def __init__(self):
        self.era = 0
        self.coin = float(EC["start_coin"])
        self.b = [["wonder", 1], ["homes", 1], ["homes", 1], ["homes", 1]]  # the starter layout

    def mult(self):
        return EC["era_mult"] ** self.era

    def rates(self):
        pop = jobs = 0
        for t, l in self.b:
            pop += TY[t]["pop"][l - 1]
            jobs += TY[t]["jobs"][l - 1]
        staff = 1.0 if jobs == 0 else min(1.0, pop / jobs)
        un = EC["unstaffed"]
        coin = 0.0
        appeal = 0.0
        bonus = 0.0
        for t, l in self.b:
            c = TY[t]["coin_h"][l - 1]
            if TY[t]["jobs"][l - 1] > 0:
                c *= un + (1 - un) * staff
            coin += c
            appeal += TY[t].get("appeal", [0, 0, 0])[l - 1]
            bonus += TY[t].get("run_bonus", [0, 0, 0])[l - 1]
        coin *= EC["income_mult"] ** self.era * (1 + min(EC["appeal_cap"], appeal))
        return coin, min(EC["run_bonus_cap"], bonus)

    def tiles(self):
        return sum(TY[t]["foot"][0] * TY[t]["foot"][1] for t, _ in self.b)

    def count(self, t):
        return len([1 for x in self.b if x[0] == t])

    def pop_jobs(self):
        return (sum(TY[t]["pop"][l - 1] for t, l in self.b), sum(TY[t]["jobs"][l - 1] for t, l in self.b))

    def new_cost(self, t, extra=0):
        return TY[t]["cost"][0] * self.mult() * EC["count_growth"] ** (self.count(t) + extra)

    def actions(self):
        """Candidate purchases: (steps, cost). A new workplace comes with the homes it needs to be staffed."""
        out = []
        grid = ERAS[self.era]["grid"]
        room = LAND_USE * grid * grid - self.tiles()
        pop, jobs = self.pop_jobs()
        for t in T["type_order"]:
            D = TY[t]
            if D["unlock"] > self.era or D.get("item") or D.get("fixed") or t == "road":
                continue
            if D["max"] and self.count(t) >= D["max"]:
                continue
            steps = [("new", t)]
            cost = self.new_cost(t)
            area = D["foot"][0] * D["foot"][1]
            need = jobs + D["jobs"][0] - pop
            k = 0
            while need > 0 and t != "homes":
                steps.append(("new", "homes"))
                cost += self.new_cost("homes", k)
                k += 1
                need -= TY["homes"]["pop"][0]
            if area + k <= room:
                out.append((steps, cost))
        for i, (t, l) in enumerate(self.b):
            if l < TY[t].get("levels", 3) and TY[t]["unlock"] <= self.era and TY[t]["cost"][l] > 0:
                out.append(([("up", i)], TY[t]["cost"][l] * self.mult()))
        return out

    def apply(self, a):
        steps, cost = a
        self.coin -= cost
        for kind, x in steps:
            if kind == "new":
                self.b.append([x, 1])
            else:
                self.b[x][1] += 1

    def snapshot(self):
        return ([list(x) for x in self.b], self.coin)

    def restore(self, snap):
        self.b = [list(x) for x in snap[0]]
        self.coin = snap[1]


def simulate(verbose=False):
    town = Town()
    h = 0.0       # play hours
    real = 0.0    # wall-clock hours
    reached = {0: (0.0, 0.0)}
    boss_at = {0: 0.0}
    from_runs = from_idle = 0.0
    log = []
    while h < 400 and town.era < len(ERAS) - 1:
        S = reach(h)
        score, minutes = run_model(S)
        idle, bonus = town.rates()
        run_coin = score * EC["coin_per_score"] * (1 + bonus) * (60.0 / minutes) * DT
        town.coin += run_coin + idle * DT
        from_runs += run_coin
        from_idle += idle * DT
        h += DT
        real += DT
        if (h % SESSION_H) < DT * 0.5 or (h % SESSION_H) > SESSION_H - DT * 0.5:
            off = min(GAP_H, EC["offline_cap_h"])
            idle, _ = town.rates()
            town.coin += idle * off
            from_idle += idle * off
            real += GAP_H
        # advance
        nxt = ERAS[town.era + 1]
        boss_ok = S >= min(nxt["gate"])
        if boss_ok and nxt["idx"] not in boss_at:
            boss_at[nxt["idx"]] = h
        if boss_ok and town.coin >= nxt["milestone"]:
            town.coin -= nxt["milestone"]
            town.era += 1
            reached[town.era] = (h, real)
            log.append("%6.1f h  era %d %s" % (h, town.era, nxt["name"]))
            continue
        # buy the best payback
        run_h = score * EC["coin_per_score"] * (60.0 / minutes)
        idle_factor = 1 + min(GAP_H, EC["offline_cap_h"]) / SESSION_H
        while True:
            base_idle, base_bonus = town.rates()
            best = None
            for a in town.actions():
                cost = a[1]
                if cost > town.coin:
                    continue
                if boss_ok and town.coin - cost < nxt["milestone"] * 0.5:
                    continue  # saving for the milestone
                snap = town.snapshot()
                town.apply(a)
                i2, b2 = town.rates()
                town.restore(snap)
                value = (i2 - base_idle) * idle_factor + (b2 - base_bonus) * run_h
                if a[0][0] == ("new", "barracks") and town.count("barracks") == 0:
                    value = max(value, cost / PAYBACK_H)  # the guard is worth having
                if a[0][0][1] == "decor" and town.count("decor") < 2 * town.era + 2:
                    value = max(value, cost / PAYBACK_H)  # players like a pretty town
                if value <= 0:
                    continue
                pb = cost / value
                if pb <= PAYBACK_H and (best is None or pb < best[0]):
                    best = (pb, a)
            if best is None:
                break
            town.apply(best[1])
    total = from_runs + from_idle
    return reached, log, town, from_idle / max(1.0, total), boss_at


def main():
    verbose = "--verbose" in sys.argv
    reached, log, town, idle_share, boss_at = simulate(verbose)
    lines = ["Town pacing (session %.1f h play, %.0f h away, offline cap %d h; score->coin %.3f)" % (
        SESSION_H, GAP_H, EC["offline_cap_h"], EC["coin_per_score"]), ""]
    lines.append("%-4s %-22s %-12s %10s %9s %8s %7s %8s" % ("era", "name", "gate", "milestone", "play h", "days", "reach", "boss h"))
    for E in ERAS:
        i = E["idx"]
        if i in reached:
            ph, rh = reached[i]
            lines.append("%-4d %-22s %-12s %10d %9.1f %8.1f %7.0f %8.1f" % (i, E["name"], "/".join(map(str, E["gate"])) or "-",
                                                                     E["milestone"], ph, rh / 24.0, reach(ph), boss_at.get(i, -1)))
        else:
            lines.append("%-4d %-22s %-12s %10d %9s" % (i, E["name"], "/".join(map(str, E["gate"])) or "-", E["milestone"], "not reached"))
    idle, bonus = town.rates()
    lines.append("")
    lines.append("final town: %d buildings, %s, idle %.0f coin/h, run bonus +%d%%, idle share of all coin %.0f%%" % (
        len(town.b), ", ".join("%s x%d" % (t, town.count(t)) for t in T["type_order"] if town.count(t)), idle, bonus * 100, idle_share * 100))
    lines.append("run score per play hour: " + ", ".join(
        "stage %d %.0f" % (s, run_model(s)[0] * 60 / run_model(s)[1]) for s in (4, 15, 30, 60, 100)))
    if verbose:
        lines += [""] + log
    print("\n".join(lines))


if __name__ == "__main__":
    main()
