#!/usr/bin/env python3
"""Build a standing notice slide (book/standing_slides.json) in a store's own look.
usage: make_notice_page.py --key giftrocker --all            -> <store>-giftrocker.html for every store the notice covers
       make_notice_page.py --key giftrocker --store lolas     -> lolas-giftrocker.html
A standing slide plays after the pre-shift board on <store>-resos.html until its "until" date (ET, inclusive);
preshift.embed_page() adds it on every build and every embed, so the scheduled job keeps it without extra steps.
(Tim, 12.17.26: Gift Rocker FAQs on every store's pre-shift through 12.31.26.)"""
import json, base64, html, argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
e = lambda s: html.escape(str(s), quote=False)

def load():
    return json.load(open(os.path.join(HERE, "standing_slides.json"), encoding="utf-8"))

def build(n, store):
    import build_book as B
    T = dict(B.THEMES[B.STORES[store]["theme"]])
    if store == "lakehouse":
        T["hot"] = "#ffffff"          # Lakehouse style guide: no gold
    b64 = base64.b64encode(open(T["logo"], "rb").read()).decode()
    gf = (f"@import url('https://fonts.googleapis.com/css2?family={T['gfont']}&display=swap');") if T.get("gfont") else ""
    up = "text-transform:uppercase;" if T.get("head_upper") else ""
    name = T["name"].replace("Bar Italia Lakewood Ranch", "Bar Italia Sarasota")
    steps = "".join(f'<div class="step"><div class="n">{i}</div><div class="st"><div class="h">{e(h)}</div><div class="p">{e(p)}</div></div></div>'
                    for i, (h, p) in enumerate(n["steps"], 1))
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(name)} · {e(n["title"])}</title>
<style>
{gf}
:root{{--bg:{T["bg"]};--ink:{T["ink"]};--muted:{T["muted"]};--dim:{T["dim"]};--accent:{T["accent"]};--accent2:{T["accent2"]};--panel:{T["panel"]};--line:{T["line"]};--hot:{T["hot"]};--head:{T["head_font"]};--num:{T["num_font"]};--body:{T["body_font"]}}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:var(--bg);color:var(--ink);font-family:var(--body)}}
.pane{{position:relative;width:1920px;height:1080px;overflow:hidden}}
.hdr{{height:158px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;border-bottom:1px solid var(--line)}}
.hdr img{{height:{min(T.get("logo_h",100),112)}px;max-width:560px;display:block;object-fit:contain}}
.shiftlab{{text-align:right}}
.big{{font-family:var(--head);font-size:62px;line-height:1;{up}letter-spacing:4px;font-weight:700}}
.date{{font-family:var(--body);font-size:23px;letter-spacing:3px;color:var(--accent2);text-transform:uppercase;margin-top:10px;font-weight:700}}
.upd{{font-family:var(--body);font-size:16px;letter-spacing:3px;color:var(--dim);text-transform:uppercase;margin-top:6px}}
.body{{height:874px;padding:34px 64px 30px;display:flex;flex-direction:column;gap:22px}}
.step{{flex:1 1 0;min-height:0;background:var(--panel);border-left:6px solid var(--hot);padding:0 44px;display:flex;align-items:center;gap:44px;overflow:hidden}}
.step:first-child{{flex:0.62 1 0}}
.n{{font-family:var(--num);font-size:120px;line-height:1;font-weight:700;color:var(--accent2);flex:0 0 90px;text-align:center}}
.h{{font-family:var(--body);font-size:26px;letter-spacing:5px;text-transform:uppercase;color:var(--accent2);font-weight:700;margin-bottom:10px}}
.p{{font-size:36px;line-height:1.28}}
.foot{{flex:0 0 auto;font-size:28px;letter-spacing:1px;color:var(--muted);text-align:center;padding:2px 0 0}}
.ftr{{position:absolute;left:0;right:0;bottom:0;height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 64px;font-family:var(--body);font-size:15px;letter-spacing:3px;text-transform:uppercase;color:var(--dim);border-top:1px solid var(--line);background:var(--bg)}}
</style></head><body>
<div class="pane">
  <div class="hdr">
    <div class="logowrap"><img src="data:image/png;base64,{b64}" alt="{e(name)}"></div>
    <div class="shiftlab"><div class="big">{e(n["title"])}</div><div class="date">{e(n["sub"])}</div><div class="upd">{e(n.get("note",""))}</div></div>
  </div>
  <div class="body">{steps}<div class="foot">{e(n.get("foot",""))}</div></div>
  <div class="ftr"><span>{e(name)} · Pre-Shift</span><span>Staff only</span></div>
</div>
</body></html>'''

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--key", required=True); ap.add_argument("--store"); ap.add_argument("--all", action="store_true"); ap.add_argument("--outdir", default=".")
    a = ap.parse_args()
    import build_book as B
    n = next(x for x in load() if x["key"] == a.key)
    stores = [s for s in B.STORES if n["stores"] == "all" or s in n["stores"]] if a.all else [a.store]
    for s in stores:
        out = os.path.join(a.outdir, f"{s}-{a.key}.html")
        open(out, "w", encoding="utf-8").write(build(n, s)); print("wrote", out)
