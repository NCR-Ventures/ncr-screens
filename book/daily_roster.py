#!/usr/bin/env python3
"""daily_roster.py - read R365's subscribed "Daily Roster Report" PDF (Tim's 4:30 am emails, one per building).

Layout (Microsoft Reporting Services, landscape 792pt wide): header "Daily Roster - <n> - <Building>", the date,
then two columns, AM (x < 360) and PM (x >= 360). Each column has sections "<Job> (<hours>)  Shift Time  OT"
followed by rows "<Full Name>  [station]  <start> - <end>". A long name wraps onto a line of its own (ignored).
Sections continue onto page 2.

usage: python3 book/daily_roster.py <pdf> --outdir <scratch>
  writes <store>-roster.json for every store the PDF covers (the Cedar Creek PDF covers beachwood AND bibeachwood:
  "BI ..." jobs go to Bar Italia Beachwood, "CC ..."/"CCG ..." jobs to Cedar Creek, shared jobs (Dish, Mgr BOH,
  MGR FOH) to both). Prints one summary line per store. First names only leave this script (plus a last initial
  when two people in the building share a first name). Shape matches what roster_team.py reads:
  {"date", "building", "store", "shifts": [{"display", "group", "job", "side": "AM"|"PM", "h0", "h1", "t"}], "warnings"}
"""
import re, json, os, sys, argparse, datetime as dt

STORES = [  # (match in header building name, lowercase) -> store keys
    ("17 river", ["17river"]), ("lakehouse", ["lakehouse"]), ("lola", ["lolas"]), ("jojo", ["jojos"]),
    ("cedar creek", ["beachwood", "bibeachwood"]), ("arlington", ["arlington"]), ("easton", ["etc"]),
    ("winter park", ["winterpark"]), ("sarasota", ["sarasota"]), ("lakewood ranch", ["sarasota"]),
    ("lakewood", ["lakewood"]),
]
JOB = [  # (regex on the job label, display group); first match wins
    (r"mtg|meeting|orientation", None),                     # meetings: not on the board
    (r"mgr\s*foh|manager\s*foh|foh\s*mgr", "FOH Managers"),
    (r"mgr\s*boh|manager\s*boh|boh\s*mgr|chef", "Chefs"),
    (r"svr\s*asst|server\s*asst|busser|runner", "Server Assistants"),
    (r"server", "Servers"),
    (r"bar", "Bartenders"),
    (r"host", "Hosts"),
    (r"prep", "Prep"),
    (r"dish|utility", "Dish"),
    (r"cook|training\s*boh|line", "Cooks"),
]
TIME = re.compile(r"^(\d{1,2})(?::(\d{2}))?([ap])$")

def hour(tok):
    m = TIME.match(tok)
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    return h % 12 + (12 if ap == "p" else 0) + mi / 60.0

def short(tok):
    m = TIME.match(tok)
    return f"{m.group(1)}{'' if not m.group(2) or m.group(2) == '00' else ':' + m.group(2)}{m.group(3)}"

def group_for(job):
    j = job.lower()
    for rx, g in JOB:
        if re.search(rx, j):
            return g
    return job

def brand_for(job):
    j = job.strip().lower()
    if j.startswith("bi "):
        return "BI"
    if j.startswith("cc ") or j.startswith("ccg "):
        return "CC"
    return ""

def first(full):
    toks = full.split()
    if len(toks) > 1 and len(toks[0]) == 1:
        return toks[1]
    return toks[0] if toks else full

def parse(pdf):
    import pdfplumber
    building, date, warnings, rows = "", "", [], []
    with pdfplumber.open(pdf) as doc:
        mid = doc.pages[0].width / 2 - 36          # 360 on a 792pt page
        job = {"AM": None, "PM": None}
        for pg in doc.pages:
            lines = {}
            for w in pg.extract_words():
                lines.setdefault(round(w["top"]), []).append(w)
            for top in sorted(lines):
                ws = sorted(lines[top], key=lambda w: w["x0"])
                text = " ".join(w["text"] for w in ws)
                if text.startswith("Daily Roster -"):
                    building = re.sub(r"^Daily Roster -\s*\d+\s*-\s*", "", text).strip(); continue
                m = re.match(r"\w+day, (\w+ \d+, \d{4})", text)
                if m and not date:
                    date = dt.datetime.strptime(m.group(1), "%B %d, %Y").strftime("%Y-%m-%d"); continue
                if text.startswith("Powered by") or re.match(r"^\d+/\d+/\d{4} ", text):
                    continue
                for side, lo, hi in (("AM", 0, mid), ("PM", mid, 10_000)):
                    cw = [w for w in ws if lo <= w["x0"] < hi]
                    if not cw:
                        continue
                    x0 = min(w["x0"] for w in cw) if side == "AM" else mid + 14
                    words = [w["text"] for w in cw]
                    if "Shift" in words and "Time" in words:                       # section header
                        lab = " ".join(words[:words.index("Shift")])
                        job[side] = re.sub(r"\s*\([\d.]+\)\s*$", "", lab).strip()
                        continue
                    if words in (["AM"], ["PM"]):
                        continue
                    times = [w for w in cw if TIME.match(w["text"]) and w["x0"] >= (lo or 0) + 150]
                    if len(times) < 2:
                        continue                                                     # wrapped surname line
                    name = " ".join(w["text"] for w in cw if w["x0"] < (lo or 0) + 106 and w["text"] != "-").strip()
                    if not name or not job[side]:
                        warnings.append(f"{side} row without a name or section: {' '.join(words)}"); continue
                    a, b = times[0]["text"], times[-1]["text"]
                    h0, h1 = hour(a), hour(b)
                    if h1 <= h0:
                        h1 += 24
                    rows.append(dict(name=name, job=job[side], side=side, h0=round(h0, 2), h1=round(h1, 2),
                                     t=f"{short(a)}–{short(b)}"))
    return building, date, rows, warnings

def for_store(building, date, rows, warnings, store):
    keep = []
    for r in rows:
        g = group_for(r["job"])
        if g is None:
            continue
        b = brand_for(r["job"])
        if store == "bibeachwood" and b == "CC":
            continue
        if store == "beachwood" and b == "BI":
            continue
        keep.append(dict(r, group=g))
    # one entry per person per side and job (R365 repeats a section header across the page break)
    seen, out = set(), []
    for r in keep:
        k = (r["name"], r["side"], r["group"], r["t"])
        if k not in seen:
            seen.add(k); out.append(r)
    by_first = {}
    for r in out:
        by_first.setdefault(first(r["name"]).lower(), set()).add(r["name"])
    shifts = []
    for r in out:
        f = first(r["name"])
        if len(by_first[f.lower()]) > 1:
            toks = r["name"].split()
            f = f"{f} {toks[-1][0]}." if len(toks) > 1 else f
        shifts.append(dict(display=f, group=r["group"], job=r["job"], side=r["side"], h0=r["h0"], h1=r["h1"], t=r["t"]))
    return dict(date=date, building=building, store=store, shifts=shifts, warnings=warnings)

def stores_for(building):
    b = building.lower()
    for k, v in STORES:
        if k in b:
            return v
    return []

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("pdf"); ap.add_argument("--outdir", required=True); a = ap.parse_args()
    building, date, rows, warnings = parse(a.pdf)
    stores = stores_for(building)
    if not stores:
        print(f"UNMATCHED building '{building}' ({len(rows)} rows) - no screen; skipped"); sys.exit(0)
    os.makedirs(a.outdir, exist_ok=True)
    for s in stores:
        d = for_store(building, date, rows, warnings, s)
        p = os.path.join(a.outdir, f"{s}-roster.json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        am = sum(1 for x in d["shifts"] if x["side"] == "AM"); pm = len(d["shifts"]) - am
        print(f"{s}: {building} {date} AM={am} PM={pm} -> {p}")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)
