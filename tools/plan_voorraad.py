#!/usr/bin/env python3
"""Plan all voorraad reels into posting slots (1 jan - 1 feb 2027, 12:20 and 19:20).

Rules (claude/reel-voorraad.md): window must fit, format differs from previous post,
at most 2 memes in the last 6 posts, no artist from the last 3 posts.
Items already scheduled in Metricool (field 'planned' plus 'planner') keep their slot.
Writes 'planned' (YYYY-MM-DDTHH:MM) on every item that gets a slot.
Usage: plan_voorraad.py voorraad.json [--write]
"""
import json, re, sys, random, datetime as dt

MONTHS = {"jan": 1, "feb": 2}
WEEKDAYS = {"maandag": 0, "dinsdag": 1, "woensdag": 2, "donderdag": 3, "vrijdag": 4,
            "zaterdag": 5, "zondag": 6}


def slots():
    out = []
    d = dt.date(2027, 1, 1)
    while d <= dt.date(2027, 2, 1):
        for t in ("12:20", "19:20"):
            out.append(f"{d.isoformat()}T{t}")
        d += dt.timedelta(days=1)
    return out


def fits(window, slot):
    d = dt.date.fromisoformat(slot[:10])
    w = window.lower()
    parts = [p.strip() for p in w.split(",")]
    rng = parts[0]
    lo, hi = dt.date(2027, 1, 1), dt.date(2027, 2, 1)
    m = re.match(r"(\d+)\s*(jan|feb)?\s*-\s*(\d+)\s*(jan|feb)", rng)
    if m:
        lo = dt.date(2027, MONTHS[m.group(2) or m.group(4)], int(m.group(1)))
        hi = dt.date(2027, MONTHS[m.group(4)], int(m.group(3)))
    else:
        m = re.match(r"(\d+)\s*(jan|feb)", rng)
        if m:
            lo = hi = dt.date(2027, MONTHS[m.group(2)], int(m.group(1)))
    if not (lo <= d <= hi):
        return False
    for p in parts[1:]:
        if p in WEEKDAYS and d.weekday() != WEEKDAYS[p]:
            return False
        if p == "werkdag" and d.weekday() >= 5:
            return False
    return True


def artists(it):
    if it.get("artists"):
        return set(it["artists"])
    return {s.split(" - ")[0].strip() for s in it.get("songs", [])}


def ok(seq, it, slot):
    if not fits(it["window"], slot):
        return False
    if seq and seq[-1]["format"] == it["format"]:
        return False
    last6 = seq[-5:]
    if it["format"] == "meme" and sum(x["format"] == "meme" for x in last6) >= 2:
        return False
    for x in seq[-3:]:
        if artists(x) & artists(it):
            return False
    return True


def plan(items, seed):
    rnd = random.Random(seed)
    S = slots()
    fixed = {it["planned"]: it for it in items if it.get("planner") and it.get("planned")}
    pool = [it for it in items if it["status"] in ("todo", "klaar") and not it.get("planner")]
    seq, out = [], {}
    for s in S:
        if s in fixed:
            seq.append(fixed[s]); out[s] = fixed[s]; continue
        cands = [it for it in pool if ok(seq, it, s)]
        if not cands:
            # relax the artist rule before leaving a slot empty
            cands = [it for it in pool if fits(it["window"], s) and (not seq or seq[-1]["format"] != it["format"])]
        if not cands:
            continue
        def urgency(it):
            days = [x for x in S if fits(it["window"], x) and x >= s]
            return (len(days), 0 if it["status"] == "klaar" else 1, rnd.random())
        cands.sort(key=urgency)
        it = cands[0]
        pool.remove(it); seq.append(it); out[s] = it
    return out, pool


def main():
    path = sys.argv[1]
    d = json.load(open(path))
    best = None
    for seed in range(300):
        out, left = plan(d["items"], seed)
        score = len(left)
        if best is None or score < best[0]:
            best = (score, out, left)
        if score == 0:
            break
    score, out, left = best
    for s, it in out.items():
        it["planned"] = s
    for it in left:
        it.pop("planned", None)
    for s in slots():
        it = out.get(s)
        print(s, it["nr"] if it else "--", it["format"] if it else "", it["status"] if it else "", sorted(artists(it)) if it else "")
    print("unplanned:", [it["nr"] for it in left])
    if "--write" in sys.argv:
        json.dump(d, open(path, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
