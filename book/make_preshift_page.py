#!/usr/bin/env python3
"""Build <store>-preshift.html (Lakehouse look) from a JSON of manager fields.
usage: make_preshift_page.py fields.json --out lakehouse-preshift.html
fields: date_line, upd, focus, floor, closing, chef(opt), specials[], e86, notes[]"""
import json, base64, html, argparse, os
HERE = os.path.dirname(os.path.abspath(__file__))
e = lambda s: html.escape(s, quote=False)
def build(f, logo=os.path.join(HERE, "assets", "lakehouse-wordmark.png"), title="The Lakehouse"):
    b64 = base64.b64encode(open(logo, "rb").read()).decode()
    tiles = [("Floor manager", f.get("floor")), ("Closing manager", f.get("closing")), ("Closing chef", f.get("chef"))]
    tiles = [t for t in tiles if t[1]]
    tl = "".join(f'<div class="tile"><div class="k">{k}</div><div class="v">{e(v)}</div></div>' for k, v in tiles)
    sp = ""
    if f.get("specials"):
        sp = '<div class="blk specials"><div class="k">Specials</div>' + "".join(
            f'<div class="row"><span class="dot"></span><span>{e(x)}</span></div>' for x in f["specials"]) + "</div>"
    notes = "".join(f'<div class="nrow">{e(n)}</div>' for n in f.get("notes", []))
    nb = f'<div class="blk notes"><div class="k">Notes</div>{notes}</div>' if notes else ""
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title} · Pre-Shift</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700&family=Karma:wght@400;600;700&family=Noto+Serif:ital,wght@0,400;0,600;1,400&display=swap');
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:#0e2748;color:#fff;font-family:'Noto Serif',Georgia,serif}}
.pane{{position:relative;width:1920px;height:1080px;overflow:hidden}}
.hdr{{height:158px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;border-bottom:1px solid rgba(255,255,255,0.18)}}
.hdr img{{height:104px;display:block;object-fit:contain}}
.shiftlab{{text-align:right}}
.big{{font-family:'Montserrat',Arial,sans-serif;font-size:62px;line-height:1;text-transform:uppercase;letter-spacing:4px;font-weight:700}}
.date{{font-family:'Montserrat',Arial,sans-serif;font-size:23px;letter-spacing:3px;color:#b9c6dc;text-transform:uppercase;margin-top:10px;font-weight:600}}
.upd{{font-family:'Montserrat',Arial,sans-serif;font-size:16px;letter-spacing:3px;color:rgba(255,255,255,0.5);text-transform:uppercase;margin-top:6px}}
.body{{display:grid;grid-template-columns:860px minmax(0,1fr);gap:56px;height:874px;padding:34px 64px 30px}}
.body>*{{min-height:0}}
.k{{font-family:'Montserrat',Arial,sans-serif;font-size:20px;letter-spacing:5px;text-transform:uppercase;color:#b9c6dc;font-weight:700}}
.left{{display:flex;flex-direction:column;gap:26px}}
.focus{{background:rgba(62,81,112,0.5);border-left:6px solid #ffffff;padding:34px 40px 38px;flex:1;display:flex;flex-direction:column;justify-content:center}}
.focus .k{{font-size:26px}}
.focus .v{{font-family:'Karma',Georgia,serif;font-size:104px;line-height:1.08;margin-top:18px;font-weight:600}}
.tiles{{display:grid;grid-template-columns:repeat({max(len(tiles),1)},1fr);gap:26px}}
.tile{{background:rgba(62,81,112,0.5);border-left:6px solid #b9c6dc;padding:26px 32px}}
.tile .k{{font-size:19px;letter-spacing:4px}}
.tile .v{{font-family:'Karma',Georgia,serif;font-size:56px;line-height:1.05;margin-top:10px;font-weight:600}}
.right{{display:flex;flex-direction:column;gap:26px;overflow:hidden}}
.blk{{background:rgba(62,81,112,0.5);border-left:6px solid #b9c6dc;padding:26px 32px}}
.blk .k{{margin-bottom:14px}}
.specials .row{{display:flex;align-items:flex-start;gap:18px;font-size:34px;line-height:1.2;padding:3px 0}}
.specials .dot{{flex:0 0 14px;width:14px;height:14px;border-radius:50%;background:#ffffff;margin-top:18px}}
.e86 .v{{font-size:44px;line-height:1.1}}
.notes{{flex:1;display:flex;flex-direction:column;border-left-color:#ffffff;overflow:hidden;min-height:0}}
.notes .k{{color:#ffffff}}
.nrow{{font-size:32px;line-height:1.38;padding:8px 0;border-top:1px solid rgba(255,255,255,0.18)}}
.nrow:first-of-type{{border-top:0}}
.ftr{{position:absolute;left:0;right:0;bottom:0;height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;font-family:'Montserrat',Arial,sans-serif;font-size:15px;letter-spacing:3px;text-transform:uppercase;color:rgba(255,255,255,0.5);border-top:1px solid rgba(255,255,255,0.18);background:#0e2748}}
</style></head><body>
<div class="pane">
  <div class="hdr">
    <div class="logowrap"><img src="data:image/png;base64,{b64}" alt="{title}"></div>
    <div class="shiftlab"><div class="big">Pre-Shift</div><div class="date">{e(f["date_line"])}</div><div class="upd">{e(f["upd"])}</div></div>
  </div>
  <div class="body">
    <div class="left">
      <div class="focus"><div class="k">Today’s focus</div><div class="v">{e(f.get("focus") or "—")}</div></div>
      <div class="tiles">{tl}</div>
    </div>
    <div class="right">{sp}<div class="blk e86"><div class="k">86</div><div class="v">{e(f.get("e86") or "Nothing")}</div></div>{nb}</div>
  </div>
  <div class="ftr"><span>{title} · Pre-Shift</span><span>Staff only · names stay in the building</span></div>
</div>
</body></html>'''
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("fields"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    open(a.out, "w", encoding="utf-8").write(build(json.load(open(a.fields, encoding="utf-8"))))
