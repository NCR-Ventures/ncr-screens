# Reso's slides — run book (10:15 am, 11:15 am, 2:15 pm, and 3:15 pm ET, daily)

The 11:15 run exists for the Lakehouse Mon–Thu digest. At 11:15, build only stores whose newest digest arrived after 10:15 (normally Lakehouse Mon–Thu); if nothing new, push nothing and report nothing. Arlington's dinner digest landed at 11:36 on Sat 11.21 (after the 11:15 run), so Monday 11.23 gets a one-off 11:55 am run for Arlington only; from Tuesday 11.24 Arlington is on the same schedule as everyone else (lunch 10:15, dinner 2:15). (Tim 11.21.26.)

The 3:15 run exists for 17 River and Lakewood (OH): both switch shifts at 4:00, so their dinner digests land ~3:10, after the 2:15 run. At 3:15 build only those two, and only if a digest arrived after 2:15; every other store's file stays untouched. Nothing new → push nothing, report nothing. (Tim 11.9.26.)

What: turn the OpenTable "Pre-shift Digest" emails into one `<store>-resos.html` per screen
and push them to `NCR-Ventures/ncr-screens` main. Tim points ScreenCloud at the files.

## Screens and digest matching (subject line → store)

| Output file | `--store` | Digest subject contains | Layout |
|---|---|---|---|
| lolas-resos.html | lolas | `Lola's Bistro` | full |
| 17river-resos.html | 17river | `17 River` | full. Dinner digest ~3:10 pm → built by the 3:15 run, never 2:15. Lunch digest builds at 10:15. |
| jojos-resos.html | jojos | `JoJo's Bar` (+ `Bar Fuoco` as `--email2` on Fuoco nights) | full. On Bar Fuoco nights (11/24, 11/25, 11/27, 11/28, 12/4, 12/5, 12/11, 12/12, 12/18, 12/19, 12/26 — APRES_DATES in build_book.py, which is the authority for Fuoco nights; 12/26 added 12.18.26 and is the last night) the file carries TWO full slides, 30 s each: JoJo's book, then Bar Fuoco / Après Fuoco. The 960/960 split was retired 11.24.26. A special night in `book/fuoco_events.json` (11/24 = Influencer Night, open seating, Tim's guest list) replaces the Fuoco OpenTable book on slide 2; the Fuoco digest is ignored that day. Verify both slides: `?slide=1` and `?slide=2` freeze one slide. |
| beachwood-resos.html | beachwood | `Cedar Creek` | full (CCG only — the CCG + Bar Italia split was retired 11.10.26) |
| bibeachwood-resos.html | bibeachwood | `Bar Italia` + `Beachwood` | full, own screen as of 11.10.26 |
| sarasota-resos.html | sarasota | `Bar Italia` + (`Sarasota` or `Lakewood Ranch`) | full, header "Lakewood Ranch" |
| etc-resos.html | etc | `Bar Italia` + (`Easton` or `Columbus`) | full |
| winterpark-resos.html | winterpark | `Bar Italia` + `Winter Park` | full |
| lakehouse-resos.html | lakehouse | `Lakehouse` | full, header "Today's Reso's" — **one shift a day**; digest arrives ~11:00 am Mon–Thu (built by the 11:15 run) and ~10:00 am Fri–Sun (10:15 run). The 2:15 run never rebuilds it. |
| lakewood-resos.html | lakewood | `Bar Italia` + `Lakewood` (not `Lakewood Ranch`) | full. **Lunch only Fri–Sun** — on Mon–Thu ignore any Lakewood lunch digest at the 10:15 run; the slide shows "Dinner only today" until the dinner build. Dinner digest ~3:10 pm → built by the 3:15 run, never 2:15. |
| arlington-resos.html | arlington | `Arlington` | full (added 11.19.26). **Dinner only through Mon 11.23.26** — Arlington opens for lunch Tue 11.24.26. Through Mon 11.23 OpenTable sends the dinner digest late morning (11:36 am on Sat 11.21): Sat/Sun it builds at whichever run first sees it (11:15 if landed, else 2:15); **Mon 11.23 it builds at a one-off 11:55 am run** (Arlington only, plus anything that arrived after 11:15 and was not already built). Do not expect or report a missing Arlington lunch digest before 11.24. From Tue 11.24 (Tim updates the OpenTable digest schedule Mon 11.23 afternoon): same schedule as everyone else — lunch + dinner, 7 days, lunch digest at 10:15, dinner digest at 2:15 like Lola's; the 11:15 run no longer has anything to do with Arlington. No digest → Tim sends the shift's reservations CSV and it builds with `--csv` (below); neither → leave the file untouched. (Tim 11.20.26, updated 11.21.26.) |

**Arlington pace chart = 15-minute cover flow (Dennis, 12.3.26).** `STORES["arlington"]` has `pace="15"`: the pace column plots quarter-hour bars from the reservation times (an hour-aligned 4-hour window; seatings outside it fold into the edge bars, marked +), highlights the PEAK quarter, and lists the three biggest two-quarter arrival surges. Bars sum to the hero covers. Every other store keeps the hourly chart; flip a store with `pace="15"` in STORES. **Arlington does not use Tripleseat** (`tripleseat=False`): `--events` is ignored for it, the build prints "Tripleseat ignored".

Bar Fuoco's OpenTable listing IS Après Fuoco (same restaurant; Bar Fuoco is closed for the season except those pop-up dates). Its digest arrives every day; on non-split dates ignore it silently — it is not an unmatched store and gets no slide of its own.
Unknown restaurant name in a digest → don't guess; skip it and name it in the report.

## CSV fallback (no digest)

When a store has no Pre-shift Digest (OpenTable failed to send one, or the store's digest isn't set up yet — Arlington at opening), Tim exports the shift's reservations from OpenTable (Reservations → export; file like `M-THDinner_Reservations_1528360_11-19-2026.csv`, columns TIME · PARTY SIZE · GUEST · PHONE · TABLE · NOTES AND TAGS · PAYMENT STATUS · TABLE STATUS · MADE). Save it to the scratchpad (never the repo — phone numbers) and build with `--csv <file>` instead of `--email`; `--shift` and `--date` default from the file name. Cancelled / no-show rows are dropped. "NOTES AND TAGS" is split on its headers: SPECIAL EVENTS, SPECIAL RELATIONSHIP, OTHER, FOOD & DRINK PREFERENCES → tags (a SPECIAL RELATIONSHIP counts as a manager alert, same as the digest's "Special relationships"); SEATING PREFERENCES, GENERAL NOTES, GUEST REQUESTS → request chip; VISIT NOTES → visit-note chip. Sanity check: slide covers = sum of PARTY SIZE, reservations = row count. `--events` works the same with `--csv`. (Added 11.19.26.)

## Tripleseat (private events) — every run

Abby or a manager often holds a private party in OpenTable as a party of 1, so the book under-counts. Tripleseat's "Daily Digest" (from noreply@tripleseat.com, ~6:05 am ET, subject "Daily Digest") has the truth in its "Today's Events" table: Event · Time · Location · Status · Rooms · Guests. Every run: search the mailbox for today's Daily Digest, save its body to the scratchpad as `tripleseat.html`, and pass `--events <scratch>/tripleseat.html` on every build. The script (`parse_tripleseat` / `merge_events`) does the rest per screen:
- matches a Definite event to an OpenTable reservation by guest last name, or to a lone 1–2 top within 30 minutes of the event start (placeholder hold); raises the party to the Tripleseat guest count, adds an "Event · <room>" chip, and ranks it with manager alerts;
- an event with no OpenTable reservation at all is added to the book as its own row and hour slot;
- the hero covers number grows by the difference and shows "incl. N from X private events · Tripleseat" under it;
- Tentative / Prospect events are not shown; the script prints them so the report can mention them.
The build line prints `tripleseat_added=N` and one note per adjustment. The sanity check is therefore: slide covers = digest "Total covers" + tripleseat_added. No Daily Digest today, or no events → build without `--events` (or with it; nothing changes). (Tim 11.9.26.)

## Steps

1. Load Outlook tools: `ToolSearch select:mcp__Microsoft_365__outlook_email_search,mcp__Microsoft_365__read_resource`.
2. Find today's digests. Search `folderName: "OpenTable Reports"`, `order: newest`, limit 10.
   If that folder is empty, search the Inbox with `query: "Pre-shift Digest"`, `afterDateTime: today`.
   Keep only messages from `restaurant-insights@reporting.opentable.com` received **today** (ET).
   For each store take the newest one: subject contains `Lola's Bistro` → lolas; `JoJo's Bar` → jojos;
   `Bar Fuoco` or `Après Fuoco` → fuoco (only matters on split dates).
   At the 10:15 run the digest is the Lunch one; at 2:15 it should be the Dinner one. Use whatever is newest.
3. `read_resource` each message. Save `body.content` verbatim to the scratchpad as `<store>.html`
   (never into the repo — it has guest names and phone fragments). Note `receivedDateTime`.
4. `add_repo NCR-Ventures/ncr-screens` with push access, then
   `git clone --depth 1 https://github.com/NCR-Ventures/ncr-screens /home/claude/ncr-screens`.
5. Build:
   ```
   python3 book/build_book.py --store lolas --email <scratch>/lolas.html --received <iso> --events <scratch>/tripleseat.html --out lolas-resos.html
   python3 book/build_book.py --store jojos --email <scratch>/jojos.html --received <iso> --events <scratch>/tripleseat.html --out jojos-resos.html \
       [--fuoco-email <scratch>/fuoco.html --fuoco-received <iso>]   # on Après Fuoco dates, if a Fuoco digest exists
   ```
   The script decides the JoJo's + Fuoco two-slide file from the date (APRES_DATES in build_book.py); a date in book/fuoco_events.json gets that event's guest-list slide instead of the Fuoco digest.
6. Verify: `python3 book/verify.py lolas-resos.html jojos-resos.html --outdir <scratch>` → every line must be `OK`.
   Then **view each PNG** and confirm nothing is clipped or empty-looking. FAIL → fix or stop; do not push a broken slide.
7. Commit only the two HTML files (`git add lolas-resos.html jojos-resos.html`), message like
   `resos: Lola's lunch 25 cov / JoJo's lunch 15 cov — 11.9 10:15`, push to main.
   Confirm with `git show origin/main:lolas-resos.html | grep -o "Lunch Reso\|Brunch Reso\|Dinner Reso"`.
8. If a store has **no digest today**, leave its file alone and tell Tim which store is missing.
9. Report in one or two lines: store, shift, covers, reso count, anything flagged (alerts, big parties), pushed yes/no.

## Rules
- **Weekend label.** Saturday and Sunday the day shift is "Brunch Reso's" at every location, whatever OpenTable calls the shift (lunch or brunch); Monday–Friday it is "Lunch Reso's". Evenings are always "Dinner Reso's". The Lakehouse runs one card all day and stays "Today's Reso's". `shift_label()` in build_book.py decides this from the digest date. (Tim 11.29.26.)
- **Notable tables on a crowded book.** A full slide lists 11 reso's, a split half lists 6. When the book is bigger than that, `book_rows` ranks by `priority()` in build_book.py and shows the top of the list, then re-sorts by seating time: (1) manager alerts — Special relationship / VIP / alert / Friend of Owner / allergy tags; (2) parties of 6+ (`BIG_PARTY`), bigger first; (3) birthday / anniversary / celebration; (4) guest requests and visit notes; (5) any other tag (Date Night, Employee, Business Meal). Untagged deuces and 4-tops never make the list on a busy night — the "+N more on the book" line and the pace bars carry them. Within a tier, earlier seating wins. Set 11.9.26.
- Names on the board are first name + last initial. Never phone numbers, never spend.
- Style guides win: Arlington Grille cream #faf6ee / forest green #154d25 / gold #d7b772, Montserrat, bear watermark (arlington-wordmark, arlington-bear in book/assets); Lola's blue/oat milk on black beauty, JoJo's navy/PMS 540, CCG digital blue #074b64, Bar Italia green/gold, Après Fuoco cream #faf6ef with Après red #a02828 (logos from Tim 11.9.26: apres-wordmark-red / -white, apres-badge in book/assets).
- Google Fonts are blocked in the build container; the TV loads them. Fallback metrics are wider, so a fit here is a fit there.
- Never rename or re-route the live files. Tim repoints ScreenCloud.

## Pre-shift as the last slide (12.2.26, updated 12.3.26)
Every `<store>-resos.html` carries that store's manager pre-shift page (`<store>-preshift.html`) as its last slide.
`build_book.py` adds it on every build when the file exists. For a store not rebuilt this run:
`python3 book/preshift.py embed <store>-resos.html --src <store>-preshift.html --out /tmp/x.html` then `cp /tmp/x.html <store>-resos.html` (never the same file as in and out).
The slide shows only while the page's date line matches today and the current shift (lunch before 3:25 pm, dinner after).
Verify with `<file>?asof=YYYY-MM-DDT18:00&slide=N` (N = last slide) served from a local http.server.

### Pages are built from the managers' PRESHIFT emails (12.3.26)
Managers email "PRESHIFT - <store>" to tim@ncrventures.com (Jerome/Preshift folder). The scheduled job turns the newest one per store into the page:
`python3 book/make_preshift_page.py fields.json --store <store> --out <store>-preshift.html`
fields.json: date_line ("Thursday, December 3 · Lunch|Dinner"), upd ("From the floor manager · updated 9:39 am"), focus, floor, closing, chef, specials[], e86, notes[], extra[[label,text]].
Every store uses its own theme from `THEMES` in build_book.py (store keys = STORES keys: lolas jojos beachwood bibeachwood sarasota etc winterpark lakewood 17river lakehouse arlington). Lakehouse: no gold.
Subject to store: Flats/Lakehouse -> lakehouse; JoJo's/JJ/Fuoco -> jojos; Lola's/LB -> lolas; 17 River/17 -> 17river; CCG/Cedar Creek -> beachwood; Bar Italia Beachwood/BI Beachwood -> bibeachwood; Sarasota/Lakewood Ranch/LWR -> sarasota; Lakewood/LW -> lakewood; Winter Park/WP -> winterpark; Easton/ETC/Columbus -> etc; Arlington/AG -> arlington. Plain "Beachwood" is ambiguous (two screens): report it, build neither.
Sent before 1 pm = Lunch, else Dinner. An @ncrventures.com sender is home office (announcement): not built by this job.
Pictures in the email are used. A staff schedule/roster image or PDF (R365 grid with employee names) is read and transcribed into `team` as [role, "First name · shift"] rows (first names only, no last names, no hours totals or pay) — the schedule image itself is never published. Any other image (food, specials, flyer, handwritten note) goes in `photos` (file paths, up to two; resized and embedded in the page). Tiny inline signature or logo images are skipped.

### R365 Daily Roster feeds every pre-shift board (Tim, 12.8.26)
R365 Report Subscriptions email Tim one "Daily Roster" PDF per building at 4:30 am ET (sender noreply@restaurant365.com). Tim never opens them; the Reso's job reads them every run.
1. Parse: `python3 -I book/daily_roster.py <pdf> --outdir <scratch>` (needs pdfplumber). It reads the building from the PDF header ("Daily Roster - 8 - LOLA'S") and writes <store>-roster.json for each store it covers: first names only (last initial when two people share one), AM/PM column, job group. The Cedar Creek PDF covers both Beachwood screens: "BI ..." jobs go to bibeachwood, "CC"/"CCG" jobs to beachwood, Dish / Mgr BOH / MGR FOH to both. Meetings/training rows are dropped. A building with no screen prints UNMATCHED and is skipped. (`preshift.py roster` is the older reader for Scheduler prints that managers attach; it does not read the subscription PDF.)
   The 10 subscriptions as of 12.9.26 (views "lola roster", "17 roster", "jojos roster", "Lakehouse roster", "CCG Roster", "sara roster", "wp roster", "etc roster", "LW Roster", "AG Roster") arrive 4:01-4:31 am from noreply@restaurant365.com, subject "R365 Reports: Daily Roster Report as of <date> at <time>" (same subject for every building).
2. Rows for the current shift: `python3 book/roster_team.py <scratch>/<store>-roster.json --shift lunch|dinner` (full, up to 14 rows) or add `--compact` when the board also has the manager's email (5 rows: Managers, Servers, Bar, Hosts / SA, Kitchen by first name). Lunch = the PDF's AM column; dinner = the PM column plus AM people still on at 6 pm (managers, doubles), minus anyone gone before 5 pm.
3. Manager email today → its fields plus `team` (compact rows). The R365 roster wins over any schedule picture the manager attached.
4. No manager email → roster-only board: `{"date_line": ..., "upd": "From the R365 roster · no pre-shift email yet", "roster_only": true, "team": [full rows]}`. Tim chose this 12.8.26: every store with a roster gets a board every shift.
5. No roster for a store → board works exactly as before.
On a combined board the team block sits under the manager tiles on the left; both layouts shrink the team type on load until it fits. Still render and VIEW every page at 1920x1080.

## Standing slides after the pre-shift board (Tim, 12.17.26)
A standing notice plays as its own slide right after the pre-shift board on every `<store>-resos.html` until its end date. First one: **Gift Rocker FAQs, all 11 stores, through 12.31.26** (guest cannot find an e-gift card or receipt: Promotions folder, Resend Certificate / Resend Receipt, Create Paper Certificate).
- `book/standing_slides.json` lists them: key, until (YYYY-MM-DD, ET, inclusive), stores ("all" or a list), title, sub, steps, foot.
- `python3 book/make_notice_page.py --key <key> --all` writes `<store>-<key>.html` in each store's own look (Lakehouse: no gold). These pages are static: build once, commit, done.
- `preshift.embed_page()` adds the slide on every build and every `preshift.py embed`, so the scheduled job needs no extra step. It shows whenever the date is on or before `until`, even when the board itself is hidden (stale date or wrong shift); after `until` the page drops it on its own and new builds stop adding it.
- Verify: `<store>-resos.html?asof=<today>T18:00&slide=3` (slide 2 when the board is hidden; one more on a JoJo's Fuoco night).
- To end one early or add another: edit standing_slides.json, run make_notice_page.py for a new key, re-embed every store, push.
- **Timing (Tim, 12.17.26):** every slide shows for 30 seconds (`SLIDE_SECONDS = 30` in build_book.py; `embed_page` default 30). Reso's + Pre-Shift + Gift Rocker = 1:30, which is the duration Tim sets on the item in ScreenCloud. A JoJo's Fuoco night has four slides (2:00); a screen whose board is hidden has two (1:00).
