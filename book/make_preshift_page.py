#!/usr/bin/env python3
"""Build <store>-preshift.html in a store's own look (colors, fonts, logo from build_book.THEMES).
usage: make_preshift_page.py fields.json --store lakehouse --out lakehouse-preshift.html
stores: lolas jojos beachwood bibeachwood sarasota etc winterpark lakewood 17river lakehouse arlington
fields.json: date_line, upd, focus, floor, closing, chef(opt), specials[](opt), e86, notes[](opt), extra[](opt: [label, text]), photos[](opt: image file paths from the email), team[](opt: [[role, "First name 11a-8p"], ...])
  roster_only (opt, true): no manager email today; the board is just the R365 roster (team rows), full width.
  roster_source (opt): footer-free note under the date, e.g. "From the R365 roster · 4:30 am"."""
import json, base64, html, argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
e = lambda s: html.escape(str(s), quote=False)

def _photo(path, maxw=1100):
    import io
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode()

def _ppl(t):
    """keep each "Name 4p–close" together so a time never breaks across lines"""
    return ", ".join(f'<span style="white-space:nowrap">{e(x)}</span>' for x in str(t).split(", "))

def _roster_only(f, T, b64, mark, gf, up, name):
    """Roster-only board (Tim, 12.8.26): no manager PRESHIFT email, so the TV shows the R365 crew for this shift.
    team rows flow down two columns; up to ~14 rows fit."""
    team = f.get("team") or []
    rows = "".join(f'<div class="trow"><span class="tr">{e(r)}</span><span class="tt">{_ppl(t)}</span></div>' for r, t in team)
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(name)} · Pre-Shift</title>
<style>
{gf}
:root{{--bg:{T["bg"]};--ink:{T["ink"]};--muted:{T["muted"]};--dim:{T["dim"]};--accent:{T["accent"]};--accent2:{T["accent2"]};--panel:{T["panel"]};--line:{T["line"]};--hot:{T["hot"]};--head:{T["head_font"]};--num:{T["num_font"]};--body:{T["body_font"]}}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:var(--bg);color:var(--ink);font-family:var(--body)}}
.pane{{position:relative;width:1920px;height:1080px;overflow:hidden}}
.mark{{position:absolute;right:64px;bottom:70px;width:440px;opacity:.10;pointer-events:none}}
.hdr{{height:158px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;border-bottom:1px solid var(--line);position:relative;z-index:2}}
.hdr img{{height:{min(T.get("logo_h",100),112)}px;max-width:560px;display:block;object-fit:contain}}
.shiftlab{{text-align:right}}
.big{{font-family:var(--head);font-size:62px;line-height:1;{up}letter-spacing:4px;font-weight:700}}
.date{{font-family:var(--body);font-size:23px;letter-spacing:3px;color:var(--accent2);text-transform:uppercase;margin-top:10px;font-weight:700}}
.upd{{font-family:var(--body);font-size:16px;letter-spacing:3px;color:var(--dim);text-transform:uppercase;margin-top:6px}}
.body{{height:874px;padding:40px 64px 78px;position:relative;z-index:2;display:flex}}
.blk{{flex:1;min-height:0;background:var(--panel);border-left:6px solid var(--hot);padding:30px 44px 26px;display:flex;flex-direction:column;overflow:hidden}}
.k{{font-family:var(--body);font-size:26px;letter-spacing:5px;text-transform:uppercase;color:var(--accent2);font-weight:700;margin-bottom:16px}}
.grid{{flex:1;min-height:0;column-count:2;column-gap:72px;column-fill:auto}}
.trow{{break-inside:avoid;display:flex;gap:24px;font-size:34px;line-height:1.25;padding:10px 0;border-top:1px solid var(--line)}}
.trow .tr{{color:var(--accent2);font-weight:700;letter-spacing:2px;text-transform:uppercase;font-size:22px;align-self:center;flex:0 0 230px}}
.trow .tt{{flex:1}}
.ftr{{position:absolute;left:0;right:0;bottom:0;height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;font-family:var(--body);font-size:15px;letter-spacing:3px;text-transform:uppercase;color:var(--dim);border-top:1px solid var(--line);background:var(--bg);z-index:3}}
</style></head><body>
<div class="pane">
  {mark}
  <div class="hdr">
    <div class="logowrap"><img src="data:image/png;base64,{b64}" alt="{e(name)}"></div>
    <div class="shiftlab"><div class="big">Pre-Shift</div><div class="date">{e(f["date_line"])}</div><div class="upd">{e(f.get("upd") or "From the R365 roster")}</div></div>
  </div>
  <div class="body"><div class="blk team"><div class="k">Today’s team</div><div class="grid">{rows}</div></div></div>
  <div class="ftr"><span>{e(name)} · Pre-Shift</span><span>Staff only · names stay in the building</span></div>
</div>
<script>
(function fit(){{var g=document.querySelector('.grid');if(!g)return;var fs=34,ts=22;
function over(){{return g.scrollWidth>g.clientWidth+1||g.scrollHeight>g.clientHeight+1;}}
while(over()&&fs>20){{fs-=1;ts=Math.max(16,ts-0.6);document.querySelectorAll('.trow').forEach(function(r){{r.style.fontSize=fs+'px';r.style.paddingTop=r.style.paddingBottom=Math.max(4,fs*0.28)+'px';r.querySelector('.tr').style.fontSize=ts+'px';}});}}
if(!fit.done){{fit.done=1;if(document.fonts)document.fonts.ready.then(fit);window.addEventListener('load',fit);}}
}})();
</script>
</body></html>'''

def build(f, store):
    import build_book as B
    T = dict(B.THEMES[B.STORES[store]["theme"]])
    if store == "lakehouse":
        T["hot"] = "#ffffff"          # Lakehouse style guide: no gold
    b64 = base64.b64encode(open(T["logo"], "rb").read()).decode()
    mark = ""
    if T.get("mark") and os.path.exists(T["mark"]):
        mark = f'<img class="mark" src="data:image/png;base64,{base64.b64encode(open(T["mark"],"rb").read()).decode()}" alt="">'
    gf = (f"@import url('https://fonts.googleapis.com/css2?family={T['gfont']}&display=swap');") if T.get("gfont") else ""
    up = "text-transform:uppercase;" if T.get("head_upper") else ""
    name = T["name"].replace("Bar Italia Lakewood Ranch", "Bar Italia Sarasota")
    if f.get("roster_only"):
        return _roster_only(f, T, b64, mark, gf, up, name)
    tiles = [("Floor manager", f.get("floor")), ("Closing manager", f.get("closing")), ("Closing chef", f.get("chef"))]
    tiles = [t for t in tiles if t[1]]
    tl = "".join(f'<div class="tile"><div class="k">{k}</div><div class="v">{e(v)}</div></div>' for k, v in tiles)
    sp = ""
    if f.get("specials"):
        sp = '<div class="blk specials"><div class="k">Specials</div>' + "".join(
            f'<div class="row"><span class="dot"></span><span>{e(x)}</span></div>' for x in f["specials"]) + "</div>"
    notes = "".join(f'<div class="nrow">{e(n)}</div>' for n in f.get("notes", []))
    nb = f'<div class="blk notes"><div class="k">Notes</div>{notes}</div>' if notes else ""
    photos = [x for x in f.get("photos", []) if x][:2]
    ph = ""
    if photos:
        ph = '<div class="blk photos" style="--n:%d">%s</div>' % (len(photos), "".join(
            f'<div class="ph"><img src="data:image/jpeg;base64,{_photo(x)}" alt=""></div>' for x in photos))
    team = f.get("team") or []
    tm = ""
    if team:
        tm = '<div class="blk team"><div class="k">Today’s team</div>' + "".join(
            f'<div class="trow"><span class="tr">{e(r)}</span><span class="tt">{_ppl(t)}</span></div>' for r, t in team) + "</div>"
    extra = "".join(f'<div class="blk extra"><div class="k">{e(k)}</div><div class="v">{e(v)}</div></div>' for k, v in f.get("extra", []))
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(name)} · Pre-Shift</title>
<style>
{gf}
:root{{--bg:{T["bg"]};--ink:{T["ink"]};--muted:{T["muted"]};--dim:{T["dim"]};--accent:{T["accent"]};--accent2:{T["accent2"]};--panel:{T["panel"]};--line:{T["line"]};--hot:{T["hot"]};--head:{T["head_font"]};--num:{T["num_font"]};--body:{T["body_font"]}}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:var(--bg);color:var(--ink);font-family:var(--body)}}
.pane{{position:relative;width:1920px;height:1080px;overflow:hidden}}
.mark{{position:absolute;right:64px;bottom:70px;width:440px;opacity:.10;pointer-events:none}}
.hdr{{height:158px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;border-bottom:1px solid var(--line);position:relative;z-index:2}}
.hdr img{{height:{min(T.get("logo_h",100),112)}px;max-width:560px;display:block;object-fit:contain}}
.shiftlab{{text-align:right}}
.big{{font-family:var(--head);font-size:62px;line-height:1;{up}letter-spacing:4px;font-weight:700}}
.date{{font-family:var(--body);font-size:23px;letter-spacing:3px;color:var(--accent2);text-transform:uppercase;margin-top:10px;font-weight:700}}
.upd{{font-family:var(--body);font-size:16px;letter-spacing:3px;color:var(--dim);text-transform:uppercase;margin-top:6px}}
.body{{display:grid;grid-template-columns:860px minmax(0,1fr);gap:56px;height:874px;padding:34px 64px 30px;position:relative;z-index:2}}
.body>*{{min-height:0}}
.k{{font-family:var(--body);font-size:20px;letter-spacing:5px;text-transform:uppercase;color:var(--accent2);font-weight:700}}
.left{{display:flex;flex-direction:column;gap:26px}}
.focus{{background:var(--panel);border-left:6px solid var(--hot);padding:34px 40px 38px;flex:1;display:flex;flex-direction:column;justify-content:center}}
.focus .k{{font-size:26px}}
.focus .v{{font-family:var(--num);font-size:100px;line-height:1.08;margin-top:18px;font-weight:700}}
.left.withteam .focus{{padding:24px 36px 26px;flex:0 1 auto;min-height:0}}
.left.withteam .focus .v{{font-size:64px;margin-top:10px}}
.left.withteam .tile{{padding:18px 28px}}
.left.withteam .tile .v{{font-size:44px}}
.left .team{{flex:1 1 auto;min-height:0;overflow:hidden}}
.tiles{{display:grid;grid-template-columns:repeat({max(len(tiles),1)},1fr);gap:26px}}
.tile{{background:var(--panel);border-left:6px solid var(--accent2);padding:26px 32px}}
.tile .k{{font-size:19px;letter-spacing:4px}}
.tile .v{{font-family:var(--num);font-size:54px;line-height:1.05;margin-top:10px;font-weight:700}}
.right{{display:flex;flex-direction:column;gap:26px;overflow:hidden}}
.blk{{background:var(--panel);border-left:6px solid var(--accent2);padding:26px 32px}}
.blk .k{{margin-bottom:14px}}
.specials .row{{display:flex;align-items:flex-start;gap:18px;font-size:34px;line-height:1.2;padding:3px 0}}
.specials .dot{{flex:0 0 14px;width:14px;height:14px;border-radius:50%;background:var(--hot);margin-top:18px}}
.e86 .v{{font-size:44px;line-height:1.1}}
.extra .v{{font-size:30px;line-height:1.3}}
.notes{{flex:1 1 auto;display:flex;flex-direction:column;border-left-color:var(--hot);overflow:hidden;min-height:0}}
.hasph .notes{{flex:0 0 auto}}
.photos{{flex:1 1 0;min-height:180px;display:flex;gap:18px;padding:14px;overflow:hidden}}
.photos .ph{{flex:1;min-width:0;min-height:0;border-radius:6px;overflow:hidden}}
.photos img{{width:100%;height:100%;object-fit:cover;display:block}}
.team{{padding:20px 32px 18px}}
.team .k{{margin-bottom:8px;font-size:19px}}
.trow{{display:flex;justify-content:space-between;gap:24px;font-size:26px;line-height:1.28;padding:3px 0;border-top:1px solid var(--line)}}
.trow:first-of-type{{border-top:0}}
.trow .tr{{color:var(--accent2);font-weight:700;letter-spacing:2px;text-transform:uppercase;font-size:20px;align-self:center;flex:0 0 170px}}
.trow .tt{{flex:1;text-align:left}}
.nrow{{font-size:32px;line-height:1.38;padding:8px 0;border-top:1px solid var(--line)}}
.nrow:first-of-type{{border-top:0}}
.ftr{{position:absolute;left:0;right:0;bottom:0;height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;font-family:var(--body);font-size:15px;letter-spacing:3px;text-transform:uppercase;color:var(--dim);border-top:1px solid var(--line);background:var(--bg);z-index:3}}
</style></head><body>
<div class="pane">
  {mark}
  <div class="hdr">
    <div class="logowrap"><img src="data:image/png;base64,{b64}" alt="{e(name)}"></div>
    <div class="shiftlab"><div class="big">Pre-Shift</div><div class="date">{e(f["date_line"])}</div><div class="upd">{e(f["upd"])}</div></div>
  </div>
  <div class="body">
    <div class="left{" withteam" if team else ""}">
      <div class="focus"><div class="k">Today’s focus</div><div class="v">{e(f.get("focus") or "—")}</div></div>
      <div class="tiles">{tl}</div>{tm}
    </div>
    <div class="right{" hasph" if photos else ""}">{sp}<div class="blk e86"><div class="k">86</div><div class="v">{e(f.get("e86") or "Nothing")}</div></div>{extra}{ph}{nb}</div>
  </div>
  <div class="ftr"><span>{e(name)} · Pre-Shift</span><span>Staff only · names stay in the building</span></div>
</div>
<script>
(function fit(){{var t=document.querySelector('.left .team');if(!t)return;var fs=26,ts=20;
function over(){{return t.scrollHeight>t.clientHeight+1;}}
while(over()&&fs>17){{fs-=1;ts=Math.max(14,ts-0.5);t.querySelectorAll('.trow').forEach(function(r){{r.style.fontSize=fs+'px';r.style.lineHeight='1.22';r.querySelector('.tr').style.fontSize=ts+'px';r.querySelector('.tr').style.flexBasis='150px';}});}}
if(!fit.done){{fit.done=1;if(document.fonts)document.fonts.ready.then(fit);window.addEventListener('load',fit);}}
}})();
</script>
</body></html>'''

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("fields"); ap.add_argument("--store", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    open(a.out, "w", encoding="utf-8").write(build(json.load(open(a.fields, encoding="utf-8")), a.store))
