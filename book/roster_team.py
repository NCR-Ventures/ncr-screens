#!/usr/bin/env python3
"""roster_team.py ROSTER.json --shift lunch|dinner [--compact] [--max-rows N] -> prints team rows as JSON.
Turns preshift.py's parsed R365 Daily Roster (shifts with display/group/h0/h1/t) into the pre-shift board's
"team" rows: [[role, "Karina 4p–10p, Luis 5p–close"], ...]. First names only (display already handles duplicates).
Daily Roster Report (daily_roster.py, has "side"): lunch = the AM column; dinner = the PM column plus AM people still on at 6 pm, minus anyone gone before 5 pm.
Older Scheduler-print rosters (no "side"): lunch = shifts starting before 3 pm; dinner = still working after 5 pm.
Order: managers and chefs first, then FOH, then BOH."""
import json, sys, argparse
ORDER = ["FOH Managers", "Managers", "Chefs", "Servers", "Bartenders", "Hosts", "Server Assistants",
         "Bussers", "Food Runners", "Cooks", "Line Cooks", "Prep", "Dish"]

BOH = {"Chefs", "Cooks", "Line Cooks", "Prep", "Dish"}
COMPACT = {"FOH Managers": "Managers", "Managers": "Managers", "Bartenders": "Bar", "Hosts": "Hosts / SA",
           "Server Assistants": "Hosts / SA", "Bussers": "Hosts / SA", "Food Runners": "Hosts / SA", "Servers": "Servers"}

def rows(roster, shift, max_rows=14, compact=False):
    pick = []
    for s in roster["shifts"]:
        h0, h1, side = s["h0"], s["h1"], s.get("side")
        if side:   # R365 Daily Roster Report: AM column = lunch crew; PM column (+ AM people still on at 6 pm) = dinner
            if (shift == "lunch" and side == "AM") or (shift == "dinner" and (side == "PM" or h1 >= 18) and h1 >= 17):
                pick.append(s)
        elif shift == "lunch" and h0 < 15:
            pick.append(s)
        elif shift == "dinner" and h1 > 17 and h0 < 21:
            pick.append(s)
    groups = {}
    for s in sorted(pick, key=lambda s: (s["h0"], s["display"])):
        g = s.get("group") or "Team"
        if compact:   # manager email board: 5-6 rows fit, so FOH keeps times and the kitchen goes first names only
            g = "Kitchen" if g in BOH else COMPACT.get(g, g)
            item = s["display"] if g == "Kitchen" else f'{s["display"]} {s["t"]}'
        else:
            item = f'{s["display"]} {s["t"]}'
        if item not in groups.setdefault(g, []):
            groups[g].append(item)
    order = ["Managers", "Servers", "Bar", "Hosts / SA", "Kitchen"] if compact else ORDER
    keys = sorted(groups, key=lambda g: (order.index(g) if g in order else 99, g))
    out = [[g, ", ".join(groups[g])] for g in keys]
    return out[:max_rows]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("roster"); ap.add_argument("--shift", required=True, choices=["lunch", "dinner"])
    ap.add_argument("--max-rows", type=int, default=14)
    ap.add_argument("--compact", action="store_true", help="for a board that also has the manager's email (5-6 rows)"); a = ap.parse_args()
    print(json.dumps(rows(json.load(open(a.roster, encoding="utf-8")), a.shift, 6 if a.compact else a.max_rows, a.compact), ensure_ascii=False, indent=1))
