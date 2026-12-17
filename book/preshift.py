#!/usr/bin/env python3
"""Pre-shift slides for The Daily (Easton pilot).

Two jobs:
  1. parse_roster(pdf)  - turn an R365 daily roster PDF (Gantt style, one section per position) into JSON.
  2. CSS / JS / header   - pieces build_book.page() embeds so a Reso's file can render manager slides
                           client-side from preshift/<store>.json (so a Reso's rebuild never wipes them).

CLI:  python3 preshift.py roster ETC_Daily_Roster.pdf --out ../preshift/etc-roster.json
"""
import argparse, json, re, subprocess, sys

TIME = re.compile(r"^\s*(\d{1,2}:\d{2}[ap])\s*-\s*(\d{1,2}:\d{2}[ap])\s*$")
PARTIAL_TIME = re.compile(r"^\s*\d{1,2}(:\d{2})?[ap]?\s*-?\s*\d*.*…")
SKIP = re.compile(r"Maintenance Alert|unavailability|^\s*Schedule -|^\s*(AM|PM)\b|^\s*\d{1,2}\s+\d{1,2}\s|^\s*×|^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun), ")

SECTION_NAMES = {
    "Bartenders": ("FOH", "Bartenders"), "Host/Hostess": ("FOH", "Hosts"), "MGR FOH": ("FOH", "FOH Managers"),
    "Server": ("FOH", "Servers"), "Server (cont.)": ("FOH", "Servers"), "Server Asst": ("FOH", "Server Assistants"),
    "Chef's": ("BOH", "Chefs"), "Cooks": ("BOH", "Cooks"), "Prep": ("BOH", "Prep"), "Dishwasher": ("BOH", "Dish"),
}

def to_hr(t):
    m = re.match(r"(\d{1,2}):(\d{2})([ap])", t)
    h, mi, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    h = h % 12 + (12 if ap == "p" else 0)
    return h + mi / 60.0

def end_hr(start, end):
    e = to_hr(end)
    return e + 24 if e <= to_hr(start) else e

def compact(t):
    m = re.match(r"(\d{1,2}):(\d{2})([ap])", t)
    h, mi, ap = m.group(1), m.group(2), m.group(3)
    return f"{h}{'' if mi == '00' else ':' + mi}{ap}"

def first_name(full):
    toks = full.split()
    if toks and len(toks[0]) == 1 and len(toks) > 1:   # "M Karina Bueno Vega" -> Karina
        return toks[1]
    return toks[0] if toks else full

def last_initial(full):
    toks = full.split()
    if len(toks) == 2:
        return toks[1][0]
    if len(toks) >= 3:
        return toks[-2][0]   # double surname: "Dulce Maria Gutierrez Diaz" -> G
    return ""

def parse_roster(pdf):
    raw = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    shifts, warnings = [], []
    section, pend = None, None   # pend = dict(start, end, name, role)

    def flush():
        nonlocal pend
        if pend and pend.get("name"):
            shifts.append(pend)
        pend = None

    for line in raw.splitlines():
        if not line.strip() or SKIP.search(line):
            continue
        # section label sits at column 0 (the time/name text is pushed far right)
        label = None
        body = line.strip()
        if not line.startswith(" "):
            parts = re.split(r"\s{2,}", line.rstrip(), maxsplit=1)
            label = parts[0].strip()
            body = parts[1].strip() if len(parts) > 1 else ""
        if label:
            if label in SECTION_NAMES:
                if pend is not None and not pend["name"]:
                    pend["section"] = label      # R365 prints the time first, then the section label + name
                else:
                    flush()
                section = label
            else:
                # truncated stub the R365 PDF cut off (e.g. "4…")
                warnings.append(f"entry cut off in the PDF (left off the screen): '{(label + ' ' + body).strip()}'")
                flush()
                continue
        if not body:
            continue
        m = TIME.match(body)
        if m:
            flush()
            pend = dict(section=section, start=m.group(1), end=m.group(2), name="", role="")
            continue
        if "…" in body and (PARTIAL_TIME.match(body) or (pend is None)):
            warnings.append(f"entry cut off in the PDF under {section}: '{body}' (name or time truncated by R365)")
            flush()
            pend = None
            continue
        if pend is None:
            continue
        if not pend["name"]:
            if "…" in body:
                warnings.append(f"name cut off in the PDF under {section}: '{body}'")
                pend = None
            else:
                pend["name"] = body
        elif not pend["role"]:
            pend["role"] = body
    flush()

    # "Server (cont.)" repeats the shift that straddled the page break -> drop exact duplicates
    seen, out = set(), []
    for s in shifts:
        k = (s["section"].replace(" (cont.)", ""), s["start"], s["end"], s["name"])
        if k in seen:
            continue
        seen.add(k)
        out.append(s)

    # first-name display; add a last initial only when two different people share a first name
    by_first = {}
    for s in out:
        by_first.setdefault(first_name(s["name"]).lower(), set()).add(s["name"])
    for s in out:
        f = first_name(s["name"])
        if len(by_first[f.lower()]) > 1:
            f = f"{f} {last_initial(s['name'])}."
        s["display"] = f
        s["area"], s["group"] = SECTION_NAMES[s["section"]]
        s["h0"], s["h1"] = round(to_hr(s["start"]), 2), round(end_hr(s["start"], s["end"]), 2)
        s["t"] = f"{compact(s['start'])}–{compact(s['end'])}"
    m = re.search(r"((?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)), (\w+) (\d+)\w*, (\d{4})", raw)
    date = ""
    if m:
        import datetime as dt
        date = dt.datetime.strptime(f"{m.group(2)} {m.group(3)} {m.group(4)}", "%b %d %Y").strftime("%Y-%m-%d")
    return dict(date=date, shifts=[{k: v for k, v in s.items() if k not in ("section",)} for s in out], warnings=warnings)

# ----------------------------------------------------------------------------------------------
# Client-side pieces
# ----------------------------------------------------------------------------------------------
PS_CSS = """
.slide.ps{z-index:10}
.ps .body{position:relative;z-index:1}
.ps .pstitle{font-family:var(--head);font-size:30px;color:var(--ink)}
.ps .posted{font-size:15px;color:var(--dim);letter-spacing:2px;text-transform:uppercase;margin-top:7px}
.ps .rcols{display:grid;gap:30px;height:100%}
.ps .rcol{display:flex;flex-direction:column;min-height:0;overflow:hidden}
.ps .rband{font-family:var(--body);font-weight:700;letter-spacing:5px;text-transform:uppercase;color:var(--accent2);border-bottom:2px solid var(--accent);padding-bottom:8px;margin-bottom:6px}
.ps .rflow{column-gap:34px;flex:1;min-height:0}
.ps .rsec{break-inside:avoid;margin-bottom:10px}
.ps .rsec h4{font-family:var(--body);font-weight:700;text-transform:uppercase;letter-spacing:3px;color:var(--hot);padding:6px 0 4px}
.ps .rrow{display:grid;grid-template-columns:var(--tw) 1fr;gap:12px;align-items:baseline;padding:2px 0;border-bottom:1px solid var(--line)}
.ps .rrow .rt{font-family:var(--body);color:var(--muted);white-space:nowrap;letter-spacing:.5px}
.ps .rrow .rn{font-family:var(--body);color:var(--ink);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ps .rrow .rr{font-weight:400;color:var(--accent2);margin-left:10px;letter-spacing:1px;text-transform:uppercase}
.ps .glance{display:grid;gap:30px;height:100%;grid-template-columns:600px 1fr 1fr}
.ps .gcard{background:var(--panel);border-left:6px solid var(--accent);padding:26px 32px;border-radius:2px;display:flex;flex-direction:column;min-height:0;overflow:hidden}
.ps .gcard.alert{border-left-color:var(--hot)}
.ps .gcard h3{font-family:var(--body);font-size:22px;letter-spacing:5px;text-transform:uppercase;color:var(--accent2);font-weight:700;margin-bottom:16px}
.ps .gcard.alert h3{color:var(--hot)}
.ps .bigtime{font-family:var(--num);font-weight:700;color:var(--ink);line-height:.9;letter-spacing:-4px}
.ps .gitem{font-family:var(--body);color:var(--ink);font-weight:600;line-height:1.18;padding:.2em 0;border-bottom:1px solid var(--line)}
.ps .gitem small{display:block;font-size:.62em;font-weight:400;color:var(--muted);margin-top:3px}
.ps .gstack{display:flex;flex-direction:column;gap:30px;min-height:0}
.ps .focus{font-family:var(--head);color:var(--ink);line-height:1.12}
.ps .stars{font-family:Arial,sans-serif;letter-spacing:8px;color:var(--hot)}
.ps .stars .off{color:var(--line)}
.ps .quote{font-family:var(--num);color:var(--ink);line-height:1.3;font-style:italic}
.ps .who2{font-family:var(--body);color:var(--accent2);letter-spacing:3px;text-transform:uppercase;font-weight:600}
.ps .nstaff{display:flex;gap:36px;align-items:center}
.ps .nstaff img{width:420px;height:520px;object-fit:cover;border-radius:4px;border:2px solid var(--accent)}
.ps .nstaff .nm{font-family:var(--head);font-size:88px;color:var(--ink);line-height:1}
.ps .nstaff .rl{font-family:var(--body);font-size:26px;letter-spacing:4px;text-transform:uppercase;color:var(--accent2);margin-top:12px;font-weight:600}
.ps .nstaff .bl{font-family:var(--num);font-size:34px;line-height:1.3;color:var(--ink);margin-top:22px}
.ps .tight .gcard{padding:16px 28px}.ps .tight .gcard h3{font-size:17px;margin-bottom:8px}.ps .tight .gstack{gap:18px!important}.ps .tight .board{gap:22px!important}
.ps .rl2{margin-bottom:.45em;line-height:1.25;color:var(--ink);font-weight:600}.ps .rl2 b{color:var(--hot);letter-spacing:.12em;text-transform:uppercase;margin-right:.4em}
.ps .bday{font-family:var(--body);font-size:76px;font-weight:600;color:var(--ink);padding:10px 0;border-bottom:1px solid var(--line)}
.ps .bday span{color:var(--accent2);font-weight:400;margin-left:22px;font-size:.7em}
"""

# JS: fetch the data file, build slides, gate by shift/date, rotate. {{HDR}} is replaced by Python with the header markup.
PS_JS = r"""
(function(){
  var DATA_URL = {{DATA_URL}}, SEC = {{SECONDS}}, VARS = {{VARS}}, HDR = {{HDR}}, FOOT = {{FOOT}};
  var qs = new URLSearchParams(location.search);
  var stage = document.querySelector('.stage');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function etNow(){
    var asof = qs.get('asof');                       // verification only: ?asof=2026-11-28T16:50
    var d = asof ? new Date(asof + ':00') : new Date();
    if (asof) return { date: asof.slice(0,10), h: parseInt(asof.slice(11,13),10) + parseInt(asof.slice(14,16),10)/60 };
    var p = new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(d);
    var o = {}; p.forEach(function(x){ o[x.type] = x.value; });
    return { date: o.year+'-'+o.month+'-'+o.day, h: (parseInt(o.hour,10)%24) + parseInt(o.minute,10)/60 };
  }
  // lunch 10:25a-3:25p, dinner 3:25p-2:00a (after midnight still belongs to the night before)
  function activeShift(n){
    var date = n.date, h = n.h;
    if (h < 2) { var y = new Date(date + 'T12:00:00'); y.setDate(y.getDate() - 1); date = y.toISOString().slice(0,10); return { shift:'dinner', date:date }; }
    if (h >= 10.4167 && h < 15.4167) return { shift:'lunch', date:date };
    if (h >= 15.4167) return { shift:'dinner', date:date };
    return null;
  }
  function fitH(n){ return n.toFixed(1); }
  function head(title, posted){
    return HDR.replace('{{TITLE}}', esc(title)).replace('{{POSTED}}', posted ? 'Posted ' + esc(posted) : '');
  }
  function wrap(kind, title, posted, body){
    return '<div class="slide ps" data-kind="'+kind+'" style="'+VARS+'"><div class="pane full">' + head(title, posted) +
      '<div class="body" style="height:'+(1080-160-48)+'px;padding:30px 64px 26px">'+body+'</div>' + FOOT + '</div></div>';
  }
  function fmtTime(s){ return s ? s : ''; }
  function rosterBody(block, which, rosterAll){
    var lo = which === 'lunch' ? 0 : 16.75;
    var list = (rosterAll || []).filter(function(s){ return which === 'lunch' ? s.h0 < 15 : s.h1 > 16.75; });
    var groups = {};
    list.forEach(function(s){ (groups[s.area] = groups[s.area] || {})[s.group] = (groups[s.area][s.group] || []).concat([s]); });
    function col(area, label, cols){
      var g = groups[area] || {}; var html = '';
      Object.keys(g).sort(function(a,b){ return ORDER.indexOf(a) - ORDER.indexOf(b); }).forEach(function(k){
        html += '<div class="rsec"><h4>'+esc(k)+'</h4>' + g[k].sort(function(a,b){ return a.h0 - b.h0; }).map(function(s){
          return '<div class="rrow"><span class="rt">'+esc(s.t)+'</span><span class="rn">'+esc(s.display)+(s.role?'<span class="rr">'+esc(s.role)+'</span>':'')+'</span></div>';
        }).join('') + '</div>';
      });
      var n = Object.keys(g).reduce(function(a,k){ return a + g[k].length; }, 0);
      return { n: n, html: '<div class="rcol" data-cols="'+cols+'"><div class="rband">'+label+' <span style="color:var(--dim);letter-spacing:2px;font-weight:400">'+n+'</span></div><div class="rflow" style="column-count:'+cols+'">'+html+'</div></div>' };
    }
    var boh = col('BOH', 'Back of house', 1), foh = col('FOH', 'Front of house', 2);
    if (!boh.n && !foh.n) return null;
    return '<div class="rcols" style="grid-template-columns:'+(boh.n ? '0.62fr ' : '')+(foh.n ? '1.38fr' : '')+'">' + (boh.n ? boh.html : '') + (foh.n ? foh.html : '') + '</div>';
  }
  var ORDER = ['Chefs','Cooks','Prep','Dish','FOH Managers','Bartenders','Hosts','Servers','Server Assistants'];
  function items(arr, cls){ return (arr || []).map(function(x){
    if (typeof x === 'string') return '<div class="gitem">'+esc(x)+'</div>';
    var txt = esc(x.item)+(x.note?'<small>'+esc(x.note)+'</small>':'');
    if (x.photo) return '<div class="gitem" style="display:flex;gap:.5em;align-items:center"><div style="flex:1;min-width:0">'+txt+'</div><img src="'+esc(x.photo)+'" alt="" style="width:2.6em;height:2.2em;object-fit:cover;border-radius:4px;border:2px solid var(--accent);flex:none"></div>';
    return '<div class="gitem">'+txt+'</div>'; }).join(''); }
  function glanceBody(b){
    var hasLeft = true;
    var right = '';
    var cols = [];
    var left = '<div class="gcard" style="justify-content:space-between"><div><h3>Pre-shift</h3><div class="bigtime" style="font-size:150px;white-space:nowrap">'+esc(b.start || '')+'</div>' +
      '</div>' + (b.manager ? '<div><div class="who2" style="font-size:26px">Manager on duty</div><div class="focus" style="font-size:96px;margin-top:8px">'+esc(b.manager)+'</div></div>' : '') + '</div>';
    var stack = [];
    if ((b.eighty_six||[]).length) stack.push('<div class="gcard alert" style="flex:1 1 0"><h3>86 list</h3><div class="g86" data-gfit="56">'+items(b.eighty_six)+'</div></div>');
    if ((b.specials||[]).length) stack.push('<div class="gcard" style="flex:1 1 0"><h3>Specials</h3><div class="gspec" data-gfit="56">'+items(b.specials)+'</div></div>');
    var focus = b.focus ? '<div class="gcard" style="flex:1 1 0"><h3>Our focus</h3><div class="focus" data-gfit="96" style="font-size:96px">'+esc(b.focus)+'</div></div>' : '';
    var right1 = stack.length ? '<div class="gstack">'+stack.join('')+'</div>' : '';
    var right2 = focus ? '<div class="gstack">'+focus+'</div>' : '';
    var n = (right1?1:0) + (right2?1:0);
    if (!n) return null;
    return '<div class="glance" style="grid-template-columns:600px '+(n==2?'1fr 1fr':'1fr')+'">'+left+right1+right2+'</div>';
  }
  function reviewBody(r){
    var st = Math.max(0, Math.min(5, r.stars|0));
    var stars = ''; for (var i=0;i<5;i++) stars += i < st ? '★' : '<span class="off">★</span>';
    return '<div style="display:flex;flex-direction:column;justify-content:center;height:100%;padding:0 40px"><div class="who2" style="font-size:26px">Guest review · '+esc(r.source||'')+'</div>' +
      '<div class="stars" style="font-size:150px;margin:18px 0 28px">'+stars+'</div>' +
      '<div class="quote" data-fit="1" style="font-size:72px">“'+esc(r.text)+'”</div>' +
      '<div class="who2" style="font-size:26px;margin-top:30px">'+esc(r.author||'')+(r.date?' · '+esc(r.date):'')+'</div></div>';
  }
  function notesBody(arr){
    return '<div style="display:flex;flex-direction:column;gap:6px;height:100%;justify-content:center;padding:0 40px">' + arr.map(function(x){
      return '<div class="gitem" data-fit="1" style="font-size:92px;padding:22px 0;line-height:1.1">'+esc(x)+'</div>'; }).join('') + '</div>';
  }
  function peopleBody(newstaff, bdays){
    var parts = '';
    if (newstaff && newstaff.length) {
      var n = newstaff[0];
      parts += '<div class="nstaff" style="flex:1">'+(n.photo?'<img src="'+esc(n.photo)+'" alt="">':'')+
        '<div><div class="who2" style="font-size:26px;margin-bottom:12px">Meet our newest team member</div><div class="nm">'+esc(n.name)+'</div>'+
        (n.role?'<div class="rl">'+esc(n.role)+'</div>':'')+(n.blurb?'<div class="bl">'+esc(n.blurb)+'</div>':'')+'</div></div>';
    }
    if (bdays && bdays.length) {
      parts += '<div style="display:flex;flex-direction:column;justify-content:center;'+(newstaff&&newstaff.length?'width:640px;border-left:2px solid var(--line);padding-left:40px':'flex:1;padding:0 40px')+'"><div class="who2" style="font-size:30px;margin-bottom:14px">Birthdays this week</div>' +
        bdays.map(function(b){ return '<div class="bday">'+esc(b.name)+'<span>'+esc(b.when||'')+'</span></div>'; }).join('') + '</div>';
    }
    return parts ? '<div style="display:flex;gap:40px;height:100%;align-items:stretch">'+parts+'</div>' : null;
  }

  function boardBody(b, which, rosterAll, review, ann){
    b = b || {};
    var list = (rosterAll || []).filter(function(s){ return which === 'lunch' ? s.h0 < 15 : s.h1 > 16.75; });
    var g = {}; list.forEach(function(s){ (g[s.group] = g[s.group] || []).push(s); });
    var rost = '';
    ORDER.forEach(function(k){ if (g[k]) rost += '<div class="rl2"><b>'+esc(k)+'</b> '+g[k].sort(function(a,c){return a.h0-c.h0;}).map(function(s){return esc(s.display);}).join(' · ')+'</div>'; });
    function card(cls, h, inner, fit, flex){ return '<div class="gcard '+cls+'" style="flex:'+(flex||'1 1 0')+'"><h3>'+h+'</h3><div data-gfit="'+fit+'">'+inner+'</div></div>'; }
    var c1 = [], c2 = [], c3 = [];
    c1.push('<div class="gcard" style="flex:0 0 auto"><h3>Pre-shift</h3><div class="bigtime" style="font-size:'+((ann||[]).length?84:104)+'px;white-space:nowrap">'+esc(b.start||'')+'</div>'+((b.manager||b.closing)?'<div style="display:flex;gap:40px;margin-top:14px">'+(b.manager?'<div><div class="who2" style="font-size:20px">On the floor</div><div class="focus" style="font-size:'+((ann||[]).length?42:52)+'px">'+esc(b.manager)+'</div></div>':'')+(b.closing?'<div><div class="who2" style="font-size:20px">Closing</div><div class="focus" style="font-size:'+((ann||[]).length?42:52)+'px">'+esc(b.closing)+'</div></div>':'')+'</div>':'')+'</div>');
    if (b.focus) c1.push(card('', 'Our focus', '<div class="focus">'+esc(b.focus)+'</div>', 70, '1.3 1 0'));
    if ((b.eighty_six||[]).length) c2.push(card('alert', '86 list', items(b.eighty_six), 46));
    if ((b.specials||[]).length) c2.push(card('', 'Specials', items(b.specials), 46));
    if ((b.notes||[]).length) c2.push(card('', 'Notes', items(b.notes), 40));
    if (rost) c3.push(card('', which === 'lunch' ? 'On at lunch' : 'On tonight', rost, 34, '2.2 1 0'));
    if (review && !(ann && ann.length)) {   // a home-office message takes the review's space
      var st = Math.max(0, Math.min(5, review.stars|0)), stars = ''; for (var i=0;i<5;i++) stars += i < st ? '★' : '<span class="off">★</span>';
      c3.push('<div class="gcard" style="flex:1 1 0"><h3>Guest review · '+esc(review.source||'')+'</h3><div data-gfit="34"><div class="stars" style="font-size:1.6em;letter-spacing:.12em">'+stars+'</div><div class="quote" style="margin-top:8px">“'+esc(review.text)+'”</div><div class="who2" style="font-size:.6em;margin-top:8px">'+esc(review.author||'')+'</div></div></div>');
    }
    var team = '';
    if ((b.newstaff||[]).length) { var n = b.newstaff[0];
      team += '<div style="display:flex;gap:20px;align-items:center;margin-bottom:12px">'+(n.photo?'<img src="'+esc(n.photo)+'" style="width:3.2em;height:4em;object-fit:cover;border-radius:4px;border:2px solid var(--accent)">':'')+'<div><div class="who2" style="font-size:.55em">Meet our newest</div><div class="focus" style="font-size:1.7em">'+esc(n.name)+'</div><div class="who2" style="font-size:.55em">'+esc(n.role||'')+'</div></div></div>'; }
    if ((b.birthdays||[]).length) team += '<div class="who2" style="font-size:.55em">Birthdays</div><div class="rl2" style="font-size:1.1em">'+b.birthdays.map(function(x){ return esc(x.name)+(x.when?' <span style="color:var(--accent2);font-weight:400">'+esc(x.when)+'</span>':''); }).join(' \u00b7 ')+'</div>';
    if (team) c1.push(card('', 'Our team', team, 34, ((b.newstaff||[]).length ? '1.6' : '0.8') + ' 1 0'));
    var cols = [c1, c2, c3].filter(function(c){ return c.length > (c === c1 && !b.focus ? 0 : 0); });
    if (!b.start && !b.manager && !b.focus) cols = [c2, c3].filter(function(c){ return c.length; });
    if (!rost && !Object.keys(b).length) cols = [];
    var anns = (ann || []).slice(0, 2);
    function annCard(a, big){ return '<div class="gcard alert" style="flex:1 1 0"><h3>From '+esc(a.from||'the home office')+'</h3><div style="margin:auto 0" data-gfit="'+(big ? ((ann||[]).length > 1 ? 96 : 130) : 34)+'">'+(a.photo?'<img src="'+esc(a.photo)+'" style="float:right;margin:0 0 0 24px;height:'+(big?'5em':'3.4em')+';border-radius:4px">':'')+'<div class="focus" style="font-size:1em">'+esc(a.text)+'</div></div></div>'; }
    if (!cols.length) {
      if (!anns.length) return null;
      return '<div style="display:flex;flex-direction:column;gap:26px;height:100%">'+anns.map(function(a){ return annCard(a, true); }).join('')+'</div>';
    }
    var grid = '<div class="board" style="display:grid;gap:26px;flex:1;min-height:0;grid-template-columns:'+cols.map(function(c){ return c === c1 ? '480px' : '1fr'; }).join(' ')+'">' +
      cols.map(function(c){ return '<div class="gstack" style="gap:26px">'+c.join('')+'</div>'; }).join('') + '</div>';
    if (!anns.length) return '<div style="display:flex;flex-direction:column;height:100%">'+grid+'</div>';
    return '<div class="tight" style="display:flex;flex-direction:column;gap:22px;height:100%">'+grid+'<div style="display:flex;gap:26px;height:150px;flex:0 0 150px">'+anns.map(function(a){ return annCard(a, false); }).join('')+'</div></div>';
  }
  function fit(el){
    // shrink fonts until nothing overflows its box (roster columns, long quotes)
    el.querySelectorAll('.rflow').forEach(function(f){
      var cols = parseInt(f.parentNode.getAttribute('data-cols'),10) || 1, sz = 36, tw = 150;
      function apply(){ f.style.fontSize = sz+'px'; f.parentNode.style.setProperty('--tw', tw+'px');
        f.querySelectorAll('.rt').forEach(function(e){ e.style.fontSize = (sz*0.78)+'px'; });
        f.querySelectorAll('.rn').forEach(function(e){ e.style.fontSize = sz+'px'; });
        f.querySelectorAll('.rsec h4').forEach(function(e){ e.style.fontSize = (sz*0.62)+'px'; });
        f.parentNode.querySelector('.rband').style.fontSize = Math.max(18, sz*0.6)+'px'; }
      do { tw = Math.round(sz*5.3); apply(); sz -= 1; } while (sz > 15 && (f.scrollWidth > f.clientWidth + 2 || f.scrollHeight > f.clientHeight + 2) );
      f.setAttribute('data-sz', sz+1);
    });
    el.querySelectorAll('[data-gfit]').forEach(function(q){
      var card = q.closest('.gcard'), sz = parseInt(q.getAttribute('data-gfit'),10);
      q.style.fontSize = sz+'px';
      while (sz > 20 && card.scrollHeight > card.clientHeight + 2) { sz -= 2; q.style.fontSize = sz+'px'; }
    });
    el.querySelectorAll('[data-fit]').forEach(function(q){
      var box = q.parentNode, sz = parseInt(q.style.fontSize,10);
      while (sz > 22 && box.scrollHeight > box.clientHeight + 2) { sz -= 2; q.style.fontSize = sz+'px'; }
    });
  }
  var built = null, cur = 0, timer = null;
  function build(data){
    document.querySelectorAll('.slide.ps').forEach(function(e){ e.parentNode.removeChild(e); });
    var n = etNow(), act = activeShift(n), html = '', kinds = [];
    function add(kind, h){ if (h) { html += h; kinds.push(kind); } }
    if (act && data) {
      var b = data[act.shift];
      var mine = b && b.date === act.date;          // no email for THIS shift = no manager content
      var label = act.shift === 'lunch' ? 'Lunch' : 'Dinner';
      var ann = (data.announcements || []).filter(function(x){ return x.start <= act.date && act.date <= x.end; });
      if (mine || ann.length) {
        var posted = mine ? (b.posted || '') : '';
        var rv = (mine && data.review && data.review.date_iso === act.date) ? data.review : null;
        var bd = boardBody(mine ? b : null, act.shift, (mine && data.roster && data.roster.date === act.date) ? data.roster.shifts : [], rv, ann);
        if (bd) add('board', wrap('board', label + ' pre-shift', posted, bd));
      }
    }
    stage.insertAdjacentHTML('beforeend', html);
    document.querySelectorAll('.slide.ps').forEach(function(e){ e.style.display = 'block'; fit(e); fit(e); e.style.display = ''; });
    return kinds;
  }
  function order(){
    // reso's first, then glance, roster, review, notes, people
    var rank = { board:1 };
    var all = Array.prototype.slice.call(document.querySelectorAll('.slide'));
    return all.sort(function(a,b){ return (rank[a.getAttribute('data-kind')]||0) - (rank[b.getAttribute('data-kind')]||0); });
  }
  function show(i){ var s = order(); s.forEach(function(e,j){ e.classList.toggle('on', j === i); }); }
  function refresh(first){
    fetch(DATA_URL + '?t=' + Date.now(), { cache: 'no-store' }).then(function(r){ return r.ok ? r.json() : null; }).catch(function(){ return null; }).then(function(data){
      var sig = JSON.stringify([data, etNow().date, Math.floor(etNow().h * 4)]);
      if (!first && sig === built) return;
      built = sig; build(data);
      var s = order(), want = parseInt(qs.get('slide') || '0', 10);
      if (want > 0) { cur = Math.min(want, s.length) - 1; show(cur); window.__ps = s.map(function(e){ return e.getAttribute('data-kind') || 'reso'; }); return; }
      if (cur >= s.length) cur = 0; show(cur);
      window.__ps = s.map(function(e){ return e.getAttribute('data-kind') || 'reso'; });
    });
  }
  refresh(true); setInterval(function(){ refresh(false); }, 60000);
  if (!(parseInt(qs.get('slide') || '0', 10) > 0)) setInterval(function(){ var s = order(); if (s.length > 1) { cur = (cur + 1) % s.length; show(cur); } }, SEC * 1000);
})();
"""

def header_markup(t, logo_block_html):
    return (f'<div class="hdr">{logo_block_html}<div class="shiftlab"><div class="big pstitle" style="font-size:64px;font-family:var(--head)">{{{{TITLE}}}}</div>'
            f'<div class="posted">{{{{POSTED}}}}</div></div></div>')

def build_assets(t, logo_block_html, data_url, seconds, css_vars_str, footer):
    import html as _h
    hdr = header_markup(t, logo_block_html)
    ftr = f'<div class="ftr"><span>{_h.escape(footer)}</span><span>Staff only</span></div>'
    js = (PS_JS.replace("{{DATA_URL}}", json.dumps(data_url)).replace("{{SECONDS}}", str(seconds))
          .replace("{{VARS}}", json.dumps(css_vars_str)).replace("{{HDR}}", json.dumps(hdr)).replace("{{FOOT}}", json.dumps(ftr)))
    return PS_CSS, js

def inject(page_html, t, logo_block_html, css_vars_str, data_url, seconds=12):
    """Add the pre-shift loop to a built Reso's page. Idempotent. Original slide(s) stay exactly as built;
    the original rotation script is replaced by the pre-shift rotation (it cycles every .slide)."""
    css, js = build_assets(t, logo_block_html, data_url, seconds, css_vars_str, t["footer"].split(" \u00b7 Today")[0])
    h = re.sub(r"/\* PRESHIFT-CSS \*/.*?/\* /PRESHIFT-CSS \*/", "", page_html, flags=re.S)
    h = re.sub(r"<script data-preshift>.*?</script>", "", h, flags=re.S)
    h = h.replace("</style>", "/* PRESHIFT-CSS */" + css + "/* /PRESHIFT-CSS */</style>", 1)
    a = h.find("// two-slide files")
    if a >= 0:   # drop the original rotation block (everything from the comment to the end of that IIFE)
        b = h.find("})();", a)
        h = h[:a] + h[b:]
    # single-slide files: wrap the pane(s) so the reso's is a .slide like any other
    if '<div class="slide' not in h:
        i = h.find('<div class="stage">') + len('<div class="stage">')
        j = h.find('<div class="wait">')
        h = h[:i] + '<div class="slide on" style="' + css_vars_str + '">' + h[i:j] + '</div>\n' + h[j:]
    h = h.replace("</body>", "<script data-preshift>" + js + "</script></body>")
    return h

EMBED_JS = r"""
(function(){
  var SRC = {{SRC}}, SEC = {{SECONDS}};
  var slides = [].slice.call(document.querySelectorAll('.slide'));
  var ps = document.getElementById('ps-embed');
  var MON = {january:1,february:2,march:3,april:4,may:5,june:6,july:7,august:8,september:9,october:10,november:11,december:12};
  var ASOF = new URLSearchParams(location.search).get('asof');   // verification only: 2026-12-02T18:00
  function etNow(){
    if (ASOF) return { y:+ASOF.slice(0,4), m:+ASOF.slice(5,7), d:+ASOF.slice(8,10), h:+ASOF.slice(11,13) + (+ASOF.slice(14,16))/60 };
    var p = new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(new Date()), o = {};
    p.forEach(function(x){ o[x.type] = x.value; });
    return { y:+o.year, m:+o.month, d:+o.day, h:(+o.hour % 24) + (+o.minute)/60 };
  }
  function shiftNow(n){   // lunch 10:25a-3:25p, dinner 3:25p-2:00a (after midnight belongs to the night before)
    var d = new Date(Date.UTC(n.y, n.m - 1, n.d));
    if (n.h < 2) { d.setUTCDate(d.getUTCDate() - 1); return { y:d.getUTCFullYear(), m:d.getUTCMonth()+1, d:d.getUTCDate(), s:'dinner' }; }
    if (n.h >= 10.4167 && n.h < 15.4167) return { y:n.y, m:n.m, d:n.d, s:'lunch' };
    if (n.h >= 15.4167) return { y:n.y, m:n.m, d:n.d, s:'dinner' };
    return null;
  }
  var eligible = false;
  function check(){
    fetch(SRC + '?t=' + Date.now(), { cache:'no-store' }).then(function(r){ return r.ok ? r.text() : ''; }).then(function(t){
      var m = /<div class="date">\s*(?:\w+,\s*)?(\w+)\s+(\d{1,2})\s*[·\-•]\s*(Lunch|Dinner)/i.exec(t || '');
      var cur = shiftNow(etNow()), ok = false;
      if (m && cur && MON[m[1].toLowerCase()] === cur.m && +m[2] === cur.d && m[3].toLowerCase() === cur.s) ok = true;
      if (ok && !eligible) ps.querySelector('iframe').src = SRC + '?t=' + Date.now();
      eligible = ok;
      if (!ok) ps.classList.remove('on');
    }).catch(function(){ eligible = false; ps.classList.remove('on'); });
  }
  check(); setInterval(check, 60000);
  var want = parseInt(new URLSearchParams(location.search).get('slide') || '0', 10), cur = 0;
  function extraOk(s){ var n = etNow(), t = n.y + '-' + ('0' + n.m).slice(-2) + '-' + ('0' + n.d).slice(-2); return t <= (s.getAttribute('data-until') || ''); }   // standing slides (book/standing_slides.json), ET date inclusive
  function list(){ return slides.filter(function(s){ if (s === ps) return eligible; if (s.classList.contains('ps-extra')) return extraOk(s); return true; }); }
  function show(i){ var l = list(); slides.forEach(function(s){ s.classList.remove('on'); }); if (l[i]) l[i].classList.add('on'); }
  if (want > 0) { setTimeout(function(){ show(Math.min(want, list().length) - 1); }, 900); }
  else { show(0); setInterval(function(){ var l = list(); cur = (cur + 1) % l.length; show(cur); }, SEC * 1000); }
})();
"""

def standing_slides(src):
    """Standing notice slides that play after the pre-shift board (book/standing_slides.json, pages from make_notice_page.py).
    One <store>-<key>.html per notice; shown until the notice's "until" date (ET, inclusive). (Tim, 12.17.26: Gift Rocker FAQs through 12.31.26.)"""
    import os, datetime
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "standing_slides.json")
    store = os.path.basename(src).replace("-preshift.html", "")
    if not os.path.exists(cfg):
        return ""
    from zoneinfo import ZoneInfo
    today = datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    out = ""
    for n in json.load(open(cfg, encoding="utf-8")):
        if n["until"] < today or not (n["stores"] == "all" or store in n["stores"]):
            continue
        out += (f'<div class="slide ps-extra" data-until="{n["until"]}"><iframe src="{store}-{n["key"]}.html" '
                'style="width:1920px;height:1080px;border:0;display:block" scrolling="no"></iframe></div>')
    return ("<!--ps-extra-->" + out + "<!--/ps-extra-->\n") if out else ""

def embed_page(page_html, src, seconds=12):
    """Add the store's published pre-shift page (src, e.g. etc-preshift.html) as the last slide of a Reso's page.
    The slide only joins the rotation while that page's date line matches today's date and the current shift."""
    h = re.sub(r"<script data-preshift-embed>.*?</script>", "", page_html, flags=re.S)
    h = re.sub(r'<div class="slide" id="ps-embed".*?</div>\s*(?=<!--/ps-embed-->)<!--/ps-embed-->', "", h, flags=re.S)
    if '<div class="slide' not in h:
        i = h.find('<div class="stage">') + len('<div class="stage">')
        j = h.find('<div class="wait">')
        h = h[:i] + '<div class="slide on">' + h[i:j] + '</div>\n' + h[j:]
    a = h.find("// two-slide files")
    if a >= 0 and "data-preshift-embed" not in h[:a]:
        b = h.find("})();", a)
        h = h[:a] + h[b:]
    slide = '<div class="slide" id="ps-embed"><iframe src="about:blank" style="width:1920px;height:1080px;border:0;display:block" scrolling="no"></iframe></div><!--/ps-embed-->\n'
    h = re.sub(r"<!--ps-extra-->.*?<!--/ps-extra-->\n?", "", h, flags=re.S)
    slide += standing_slides(src)
    k = h.find('<div class="wait">')
    h = h[:k] + slide + h[k:]
    js = EMBED_JS.replace("{{SRC}}", json.dumps(src)).replace("{{SECONDS}}", str(seconds))
    return h.replace("</body>", "<script data-preshift-embed>" + js + "</script></body>")

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("roster"); r.add_argument("pdf"); r.add_argument("--out")
    ij = sub.add_parser("inject"); ij.add_argument("html"); ij.add_argument("--store", required=True)
    ij.add_argument("--data", required=True); ij.add_argument("--out", required=True)
    em = sub.add_parser("embed"); em.add_argument("html"); em.add_argument("--src", required=True); em.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "embed":
        out = embed_page(open(a.html, encoding="utf-8").read(), a.src)   # read fully before opening --out (same file is fine)
        open(a.out, "w", encoding="utf-8").write(out)
        print(f"wrote {a.out}")
        return
    if a.cmd == "inject":
        sys.path.insert(0, __import__("os").path.dirname(__file__))
        import build_book as bb
        t = bb.THEMES[bb.STORES[a.store]["theme"]]
        out = inject(open(a.html, encoding="utf-8").read(), t, bb.logo_block(t), bb.css_vars(t), a.data, bb.SLIDE_SECONDS)
        open(a.out, "w", encoding="utf-8").write(out)
        print(f"wrote {a.out}")
        return
    if a.cmd == "roster":
        d = parse_roster(a.pdf)
        s = json.dumps(d, indent=1, ensure_ascii=False)
        if a.out: open(a.out, "w", encoding="utf-8").write(s)
        print(s if not a.out else f"wrote {a.out}: {len(d['shifts'])} shifts, date {d['date']}")
        for w in d["warnings"]: print("WARNING:", w, file=sys.stderr)

if __name__ == "__main__":
    main()
