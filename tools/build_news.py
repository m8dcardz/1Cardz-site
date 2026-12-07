#!/usr/bin/env python3
"""Build news.html (News Headlines page, text only, card grid) from index.html's styles and binders + tools/news.json.
Run after build_archive.py (it reuses archive.html's binder script). Add new stories to tools/news.json."""
import json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import site_parts, re, html, datetime, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
src = (root/'index.html').read_text()
# index.html may be the standalone build (with its own doctype/head wrapper): strip it back to the fragment
if src.lstrip().lower().startswith('<!doctype'):
    vp = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    src = src[src.index(vp)+len(vp):]
arch = (root/'archive.html').read_text()
news = sorted(json.loads((root/'tools'/'news.json').read_text()), key=lambda x: x['when'], reverse=True)
e = html.escape

head = src[:src.index('<style>')]
head = re.sub(r'<title>.*?</title>', '<title>1 Cardz Headlines</title>', head)
head = re.sub(r'<link rel="preload"[^>]*>\n', '', head)
head = head.replace('href="https://1cardz.news/"', 'href="https://1cardz.news/news.html"')
head = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="News Headlines: the latest trading card game news from 1Cardz.news, newest first.">', head)
style = src[src.index('<style>'):src.index('</style>')+len('</style>')]
hs = src.index('<header class="wrap cover-zone">'); header = src[hs:src.index('\n</header>', hs)+len('\n</header>')]
fs = src.index('<footer class="wrap">'); footer = src[fs:src.index('\n</footer>', fs)+len('\n</footer>')]
scrolltop = src[src.index('<script>'):src.index('</script>')+len('</script>')]
header = re.sub(r'<p class="home-intro">.*?</p>|<p>The trading card game news channel.*?</p>',
    '<p>Your daily pull of trading card game news.</p>', header, flags=re.S)
header = header.replace('<a class="btn" href="#set" id="seeLatest">See the latest</a>', '<a class="btn" href="index.html">Back home</a>')
_k = arch.index('  /* binder videos: top first, bottom last */'); a_js = arch[arch.rindex('<script>', 0, _k):arch.index('</script>', _k)]
cover_js = a_js[a_js.index('  /* binder videos: top first, bottom last */'):a_js.rindex('})();')]

GC = {"Pokémon":"#ffd23f","Magic":"#ff8a5c","One Piece":"#ff5c7a","Lorcana":"#9d8cff","Flesh and Blood":"#ff6b4a",
      "Yu-Gi-Oh!":"#c58cff","Riftbound":"#5ce1ff","Gundam":"#9fe870","Dragon Ball":"#ffb347","Star Wars":"#cfd8ff"}
def when(s):
    d = datetime.datetime.fromisoformat(s); h = d.hour % 12 or 12
    m = f":{d.minute:02d}" if d.minute else ":00"
    return f"{d.strftime('%a')}, {d.strftime('%b')} {d.day} · {h}{m} {'AM' if d.hour < 12 else 'PM'}"

import unicodedata
def story_url(n):
    """news-YYYY-MM-DD-<slug>.html (the Home headline box builds the same name in JS)"""
    t = unicodedata.normalize('NFKD', n['title']).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70].rstrip('-')
    return f"news-{n['when'][:10]}-{t}.html"

# Headlines page (Nov 16, 2026, user): only the newest 35 stories (25 on phones, hidden by CSS); each box shows the title only and
# expands down to the story when tapped. Every story still has its own page (built below from all of news.json).
shown = news[:35]
# Nov 30, 2026 (user): picture cards. Each story shows its clip's poster frame (img/clipN.jpg, 400x711),
# cropped to the top 4:5 (logo, product and host; the burned-in caption sits lower and is cut off).
try:
    _pw = {p['when']: p for p in json.loads((root/'tools'/'posts.json').read_text())}
except Exception:
    _pw = {}
tiles = []
for k, n in enumerate(shown):
    _p = _pw.get(n['when'])
    # product/card image saved for the story (news.json "image"), else the clip's poster frame
    if n.get('image') and (root/n['image']).exists():
        _pic = f'<img class="prod" src="{e(n["image"])}" alt="{e(n.get("image_alt") or n["title"])}" loading="{"eager" if k < 6 else "lazy"}" decoding="async">'
    elif _p and _p.get('clip') and (root/'img'/f"{_p['clip']}.jpg").exists():
        _pic = f'<img src="img/{_p["clip"]}.jpg" alt="{e(n["game"] + " news: " + n["title"])}" width="400" height="711" loading="{"eager" if k < 6 else "lazy"}" decoding="async">'
    else:
        _pic = f'<span class="t-noimg">{e(n["game"])}</span>'
    tiles.append(f'''        <li class="news-tile{' lead' if k == 0 else ''}{' open' if k == 1 else ''}" data-game="{e(n['game'])}" style="--c:{GC.get(n['game'], '#7cf3ff')}">
          <a class="t-link" href="{story_url(n)}">
            <span class="t-pic">{_pic}</span>
            <span class="t-txt">
              <span class="t-top"><span class="mw-game">{e(n['game'])}</span><time class="t-when" datetime="{e(n['when'])}:00+08:00">{when(n['when'])}</time></span>
              <h3 class="t-head">{e(n['title'])}</h3>
              {f'<span class="t-sum">{e(n["summary"])}</span>' if k == 0 else f'<span class="t-sum t-sum-m" id="sum{k}">{e(n["summary"])}</span>'}
              <span class="t-more">Read the story ›</span>
            </span>
          </a>{'' if k == 0 else f'<button type="button" class="t-drop" aria-expanded="{"true" if k == 1 else "false"}" aria-controls="sum{k}" aria-label="{"Hide" if k == 1 else "Show"} summary"></button><a class="t-go" href="{story_url(n)}">Read the full story ›</a>'}
        </li>''')
games = sorted({n['game'] for n in shown})
# game filter: a dropdown (Nov 30, 2026; was a row of buttons)
chips = ['<option value="all">All games</option>'] + [f'<option value="{e(g)}">{e(g)}</option>' for g in games]
first = datetime.datetime.fromisoformat(shown[-1]['when']); last = datetime.datetime.fromisoformat(shown[0]['when'])

extra_css = '''<style>
/* news headlines page: card grid */
/* intro width comes from the page heading rules in index.html */
.news .chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center;flex-basis:100%}
.chip{font-family:var(--f-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#c9cfe4;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.16);border-radius:999px;padding:8px 14px;cursor:pointer}
.chip:hover{border-color:rgba(233,196,106,.6)}
.chip[aria-pressed="true"]{background:var(--foil);border-color:var(--foil);color:var(--cover)}
.game-pick{display:flex;align-items:center;gap:12px;flex-basis:100%;width:100%;box-sizing:border-box;padding:4px 6px 4px 18px;border-radius:12px;background:linear-gradient(135deg,rgba(255,255,255,.14),rgba(255,255,255,.04));border:1px solid rgba(255,255,255,.22);box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 8px 24px rgba(0,0,0,.28);-webkit-backdrop-filter:blur(12px) saturate(140%);backdrop-filter:blur(12px) saturate(140%)}
.game-pick:focus-within{border-color:rgba(233,196,106,.75)}
.game-pick>span{flex:none;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:#aeb6d3}
.game-pick select{flex:1;min-width:0;appearance:none;-webkit-appearance:none;font-family:var(--f-mono);font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#fff;background:transparent url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%23e9c46a' stroke-width='2'/%3E%3C/svg%3E") no-repeat right 14px center;border:0;border-radius:8px;padding:12px 40px 12px 4px;cursor:pointer}
.game-pick select:focus-visible{outline:none}
.game-pick select option{background:#16224d;color:#fff;text-transform:none}
.btn.ghost{background:transparent;color:var(--foil);box-shadow:inset 0 0 0 1px rgba(233,196,106,.6)}
.news .gd{margin-top:8px}
.news-count{color:#8c93ad}
.news-grid{list-style:none;margin:0;padding:clamp(14px,2vw,22px);display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px;position:relative;z-index:4;align-items:stretch}
.news-tile{position:relative;border-radius:12px;min-width:0;overflow:hidden;
  background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 10px 24px rgba(0,0,0,.3);
  transition:transform .2s,box-shadow .2s}
.news-tile[hidden]{display:none}
.news-tile:hover{transform:translateY(-3px);box-shadow:inset 0 0 0 1px var(--c),0 16px 32px rgba(0,0,0,.42)}
.news-tile .t-link{display:grid;grid-template-rows:1fr 1fr;height:100%;color:inherit;text-decoration:none}
.news-tile .t-link:focus-visible{outline:2px solid var(--c);outline-offset:3px;border-radius:12px}
/* picture half and text half are the same height; midnight-blue backdrop from the Guides heroes */
.news-tile .t-pic{display:block;position:relative;min-height:120px;overflow:hidden;background:#121621 url(img/card-back-h.webp) center/cover no-repeat;border-bottom:3px solid var(--c)}
.news-tile .t-pic img{position:absolute;inset:0;display:block;width:100%;height:100%;object-fit:cover;object-position:50% 12%;transition:transform .5s}
.news-tile .t-pic img.prod{object-fit:contain;object-position:50% 50%;padding:10px;box-sizing:border-box;filter:drop-shadow(0 8px 14px rgba(0,0,0,.45))}
.news-tile:hover .t-pic img{transform:scale(1.04)}
/* item glow like the clip overlays: white edge + rotating cyan/magenta/gold (user, Dec 6, 2026) */
.news-tile .t-pic img.prod{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(-4px 0 12px rgba(0,229,255,.95)) drop-shadow(4px 0 12px rgba(255,0,200,.8));animation:prodGlow 3s linear infinite}
@keyframes prodGlow{
0%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(-4px 0 12px rgba(0,229,255,.95)) drop-shadow(4px 0 12px rgba(255,0,200,.8))}
33%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(0 -4px 12px rgba(255,0,200,.95)) drop-shadow(0 4px 12px rgba(255,200,40,.8))}
66%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(4px 0 12px rgba(255,200,40,.95)) drop-shadow(-4px 0 12px rgba(0,229,255,.8))}
100%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(-4px 0 12px rgba(0,229,255,.95)) drop-shadow(4px 0 12px rgba(255,0,200,.8))}}
/* phones: no big lead box at the top (user, Dec 6, 2026) */
@media (max-width:560px){.news-tile.lead{display:none}}
/* items glow out of step, so neighbours show different colours (user, Dec 6, 2026) */
.news-tile:nth-child(7n+1) .t-pic img.prod{animation-delay:-0.43s}.news-tile:nth-child(7n+2) .t-pic img.prod{animation-delay:-0.86s}.news-tile:nth-child(7n+3) .t-pic img.prod{animation-delay:-1.29s}.news-tile:nth-child(7n+4) .t-pic img.prod{animation-delay:-1.72s}.news-tile:nth-child(7n+5) .t-pic img.prod{animation-delay:-2.15s}.news-tile:nth-child(7n+6) .t-pic img.prod{animation-delay:-2.58s}.news-tile:nth-child(7n+7) .t-pic img.prod{animation-delay:-3.01s}
@media (prefers-reduced-motion:reduce){.news-tile .t-pic img.prod{animation:none}}
.news-tile .t-noimg{display:grid;place-items:center;height:100%;font-family:var(--f-display);font-weight:800;font-size:24px;color:var(--c);text-transform:uppercase}
.news-tile .t-txt{display:flex;flex-direction:column;gap:6px;padding:10px 12px 12px;flex:1}
.news-tile .t-top{display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap}
.news-tile .mw-game{background:var(--c);color:#12162b}
/* running glow on the game labels (Nov 30, 2026) */
.news-tile .mw-game{position:relative;overflow:hidden;isolation:isolate;box-shadow:0 0 10px color-mix(in srgb,var(--c) 70%,transparent);animation:tagGlow 2.4s ease-in-out infinite}
.news-tile .mw-game::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(105deg,transparent 30%,rgba(255,255,255,.85) 50%,transparent 70%);background-size:250% 100%;animation:tagRun 2.4s linear infinite}
.news-tile:nth-child(3n+2) .mw-game,.news-tile:nth-child(3n+2) .mw-game::after{animation-delay:-.8s}
.news-tile:nth-child(3n) .mw-game,.news-tile:nth-child(3n) .mw-game::after{animation-delay:-1.6s}
@keyframes tagRun{from{background-position:150% 0}to{background-position:-100% 0}}
@keyframes tagGlow{0%,100%{box-shadow:0 0 6px color-mix(in srgb,var(--c) 55%,transparent)}50%{box-shadow:0 0 16px var(--c)}}
@media (prefers-reduced-motion:reduce){.news-tile .mw-game,.news-tile .mw-game::after{animation:none}}
.news-tile .t-when{font-family:var(--f-mono);font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#8c93ad}
.news-tile .t-head{font-family:var(--f-display);font-weight:700;font-stretch:88%;font-size:17px;line-height:1.15;color:var(--c,#fff);margin:2px 0 0}
.news-tile .t-sum{color:#cfd4e6;font-size:16px;line-height:1.5;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
/* Big Cap on the summary line, in the story's colour (user, Dec 6, 2026; half size, inline on phones) */
.news-tile .t-sum .cap1,.news-tile .t-sum-m .cap1{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:23px;line-height:.8;margin:0 1px 0 0;color:var(--c)}
.news-tile.open .t-sum-m .cap1{font-size:20px}
@media (max-width:560px){.news-tile .t-sum .cap1,.news-tile .t-sum-m .cap1{float:none;font-size:22px;line-height:.8;margin:0}.news-tile.open .t-sum-m .cap1{font-size:19px}}
.news-tile .t-more{margin-top:auto;font-family:var(--f-mono);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--c)}
.news-tile:hover .t-more{text-decoration:underline}
/* phone drop-down: arrow shows the story summary (Nov 30, 2026) */
.news-tile .t-sum-m{display:none}
.news-tile .t-go{display:none}
/* drop-down on every screen size (desktop too, Nov 30, 2026): tap a box to show the summary, link at the bottom opens the story */
.news-tile:not(.lead) .t-drop{display:block}
.news-tile:not(.lead) .t-more{display:none}
.news-tile:not(.lead) .t-txt{padding-bottom:26px}
.news-tile.open .t-sum-m{display:-webkit-box;-webkit-box-orient:vertical;overflow:hidden;font-size:14px;line-height:1.45;-webkit-line-clamp:7;margin-top:2px;color:#cfd4e6}
.news-tile.open:not(.lead) .t-go{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:9px 10px 10px;border-top:1px solid color-mix(in srgb,var(--c) 45%,transparent);font-family:var(--f-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--c);text-decoration:none;text-align:right;background:rgba(0,0,0,.18)}
.news-tile.open:not(.lead) .t-go:hover{text-decoration:underline}.news-tile.open:not(.lead) .t-go:active{background:rgba(255,255,255,.06)}
.news-tile.open:not(.lead) .t-drop{bottom:38px}
/* thin divider with a running glow under the picture (desktop); phones turn it into a vertical line */
.news-tile:not(.lead) .t-pic{border-bottom:0}
.news-tile:not(.lead) .t-pic::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1.5px;z-index:2;background:linear-gradient(90deg,var(--c) 0%,var(--c) 38%,#fff 50%,var(--c) 62%,var(--c) 100%);background-size:300% 100%;box-shadow:0 0 6px var(--c);animation:lineRunX 2.6s linear infinite}
.news-tile:not(.lead):nth-child(3n+2) .t-pic::after{animation-delay:-.9s}.news-tile:not(.lead):nth-child(3n) .t-pic::after{animation-delay:-1.7s}
@keyframes lineRunX{from{background-position:100% 0}to{background-position:0 0}}
/* columns stack on their own: opening a box only pushes down the boxes under it, same 14px spacing (Dec 3, 2026) */
@media (min-width:561px){.news-grid.mason{grid-auto-rows:1px;row-gap:0;grid-auto-flow:row dense}}
@media (min-width:561px){.news-grid{align-items:start}.news-tile.open:not(.lead) .t-go{font-size:11px;letter-spacing:.05em;text-align:center}.news-tile:not(.lead) .t-link{grid-template-rows:150px auto;height:auto}.news-tile:not(.lead) .t-pic{min-height:0}}
.t-drop{display:none;position:absolute;right:4px;bottom:2px;z-index:3;width:30px;height:26px;padding:0;border:0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent}
.t-drop::before{content:"";position:absolute;left:50%;top:50%;width:0;height:0;border-left:5.1px solid transparent;border-right:5.1px solid transparent;border-top:6.4px solid var(--c);transform:translate(-50%,-35%);filter:drop-shadow(0 0 3px var(--c)) drop-shadow(0 0 7px var(--c));animation:triGlow 2.2s ease-in-out infinite;transition:transform .25s}
.news-tile.open .t-drop::before{transform:translate(-50%,-65%) rotate(180deg)}
@keyframes triGlow{0%,100%{opacity:.75}50%{opacity:1}}
.t-drop:focus-visible{outline:2px solid var(--c);outline-offset:-2px;border-radius:6px}
@keyframes lineRun{from{background-position:0 100%}to{background-position:0 0}}
@media (prefers-reduced-motion:reduce){.news-tile .t-pic::after{animation:none}.t-drop::before{transition:none;animation:none}}
@media (prefers-reduced-motion:reduce){.news-tile,.news-tile .t-pic img{transition:none}}
/* lead story: picture beside the text */
@media (min-width:640px){.news-tile.lead{grid-column:1/-1}
  .news-tile.lead .t-link{grid-template-rows:none;grid-template-columns:clamp(200px,24%,260px) 1fr}
  .news-tile.lead .t-pic{aspect-ratio:1/1;border-bottom:0;border-right:3px solid var(--c)}
  .news-tile.lead .t-txt{padding:clamp(18px,2.4vw,30px);justify-content:center;gap:10px}
  .news-tile.lead .t-head{font-size:clamp(26px,3vw,38px)}}
/* phones: one card per row */
@media (max-width:560px){.news-grid{grid-template-columns:1fr;gap:12px;padding:12px}
  .news-tile .t-pic{min-height:160px}.news-tile .t-pic img{object-position:50% 24%}.news-tile .t-txt{justify-content:center;padding:14px 16px}.news-tile .t-more{margin-top:6px}.news-tile .t-head{font-size:19px}
  .news-tile .t-head{font-size:15px}.news-tile .t-when{font-size:11px}
  .news-tile.lead{grid-column:1/-1}.news-tile.lead .t-link{grid-template-rows:auto auto}.news-tile.lead .t-pic{aspect-ratio:16/10}.news-tile.lead .t-head{font-size:22px}.news-tile.lead .t-sum{font-size:14px;-webkit-line-clamp:3}}
/* phones, after the lead story: compact rows with the picture box on the left (Nov 30, 2026) */
@media (max-width:560px){.news-grid{gap:8px}
  .news-tile:not(.lead) .t-link{grid-template-rows:none;grid-template-columns:92px 1fr;align-items:stretch;height:auto}
  .news-tile:not(.lead) .t-pic{min-height:92px;height:auto;width:100%;aspect-ratio:auto;border-bottom:0;border-right:0}
  .news-tile:not(.lead) .t-pic::after{content:"";position:absolute;top:0;right:0;bottom:0;left:auto;height:auto;width:1.5px;z-index:2;background:linear-gradient(180deg,var(--c) 0%,var(--c) 38%,#fff 50%,var(--c) 62%,var(--c) 100%);background-size:100% 300%;box-shadow:0 0 6px var(--c);animation:lineRun 2.6s linear infinite}
  .news-tile:not(.lead):nth-child(3n+2) .t-pic::after{animation-delay:-.9s}.news-tile:not(.lead):nth-child(3n) .t-pic::after{animation-delay:-1.7s}
  .news-tile.open .t-sum-m{font-size:13px;line-height:1.4;-webkit-line-clamp:5}
  .news-tile:not(.lead) .t-pic img.prod{padding:6px}.news-tile:not(.lead) .t-pic img{object-position:50% 18%}
  .news-tile:not(.lead) .t-noimg{font-size:13px}
  .news-tile:not(.lead) .t-txt{padding:7px 10px;gap:3px;justify-content:center}
  .news-tile:not(.lead) .t-head,.news-tile:not(.lead) .t-sum-m{padding-right:22px}
  .news-tile:not(.lead) .t-head{font-family:var(--f-body);font-weight:700;font-stretch:normal;letter-spacing:0;font-size:15px;line-height:1.25;margin:3px 0 0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
  .news-tile:not(.lead) .mw-game{font-size:11px;padding:2px 8px}
  .news-tile.open:not(.lead) .t-txt{padding-bottom:26px}
  .news-tile.open:not(.lead) .t-go{padding:9px 12px 10px;border-top:1px solid color-mix(in srgb,var(--c) 45%,transparent);font-family:var(--f-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--c);text-decoration:none;text-align:right;background:rgba(0,0,0,.18)}
}
</style>'''

# ---------- Guides (evergreen articles, Nov 21, 2026): tools/guides.json + tools/<fragment> ----------
try:
    guides = sorted(json.loads((root/'tools'/'guides.json').read_text()), key=lambda g: g['published'], reverse=True)
except Exception:
    guides = []
guide_css = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=Inter:wght@400;500;600&display=swap">
<style>
.guides{margin-top:clamp(22px,3vw,34px)}
.guides h2{font-family:var(--f-display);font-weight:800;font-stretch:80%;text-transform:uppercase;font-size:clamp(26px,3vw,36px);color:#fff;margin:0 0 18px}
.guides ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
.guides li a{display:block;height:100%;border-radius:12px;padding:16px 18px;text-decoration:none;color:#fff;background:linear-gradient(160deg,rgba(233,196,106,.16),rgba(255,255,255,.03));box-shadow:inset 0 0 0 1px rgba(233,196,106,.45)}
.guides li a:hover{box-shadow:inset 0 0 0 1px rgba(233,196,106,.9)}
.guides li .g{display:block;font-family:var(--f-mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--foil);margin-bottom:6px}
.guides li b{font-family:var(--f-display);font-weight:700;font-stretch:88%;font-size:20px;line-height:1.15}
.guide .body h2{font-family:var(--f-display);font-weight:800;font-stretch:88%;font-size:clamp(24px,2.6vw,32px);color:var(--foil);margin:34px 0 12px;line-height:1.1}
.guide .body h3{font-family:var(--f-display);font-weight:700;font-size:21px;color:#fff;margin:24px 0 8px}
.guide .body strong{color:#fff}
.guide-fig{margin:22px 0;max-width:100%}.guide-fig svg{display:block;width:100%;height:auto;border-radius:16px;box-shadow:0 0 0 1px rgba(124,243,255,.25),0 18px 40px rgba(0,0,0,.4)}
.guide-hero{margin:0 0 26px}
.guide-table{overflow-x:auto;margin:6px 0 18px;border-radius:12px;box-shadow:inset 0 0 0 1px rgba(124,243,255,.28);background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.02))}
.guide-table table{width:100%;border-collapse:collapse;font-size:15px}
.guide-table th{font-family:var(--f-mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#7cf3ff;text-align:left;padding:10px 14px}
.guide-table td{color:#fff;padding:9px 14px;border-top:1px solid rgba(255,255,255,.08)}
.guide .story-card{grid-template-columns:minmax(0,1fr)}.guide .body{max-width:72ch}
.story.guide .body{max-width:920px}
.story.guide .body>p,.story.guide .body>h2,.story.guide .body>h3{max-width:68ch}
.guide-products{list-style:none;margin:18px 0 22px;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px}
.guide-products.six{grid-template-columns:repeat(auto-fill,minmax(130px,1fr))}
.guide-products.two{grid-template-columns:repeat(auto-fill,minmax(220px,280px))}
.guide-products li{display:flex;flex-direction:column;gap:4px;border-radius:14px;padding:10px 10px 14px;background:linear-gradient(160deg,rgba(255,255,255,.08),rgba(255,255,255,.02));box-shadow:inset 0 0 0 1px rgba(124,243,255,.22)}
.guide-products figure{margin:0 0 6px;aspect-ratio:1/1;display:grid;place-items:center;border-radius:10px;background:radial-gradient(circle at 50% 45%,rgba(124,243,255,.12),transparent 70%)}
.guide-products img{width:100%;height:auto;display:block;filter:drop-shadow(0 10px 18px rgba(0,0,0,.5))}
.guide-products b{font-family:var(--f-display);font-weight:700;font-stretch:88%;font-size:17px;line-height:1.15;color:#fff}
.guide-products span{font-size:13px;line-height:1.4;color:#c9cfe4}
.guide-leaders{display:flex;flex-wrap:wrap;gap:18px;margin:16px 0 24px}
.guide-leaders figure{margin:0;flex:1 1 200px;max-width:260px}
.guide-leaders img{width:100%;height:auto;display:block;border-radius:12px;box-shadow:0 0 0 1px rgba(233,196,106,.6),0 18px 36px rgba(0,0,0,.5)}
.guide-leaders figcaption,.guide-photo figcaption{margin-top:8px;font-size:13px;color:#c9cfe4}
.guide-photo{margin:14px 0 18px;max-width:560px}.guide-photo img{width:100%;height:auto;display:block;border-radius:14px;background:radial-gradient(circle at 50% 40%,rgba(124,243,255,.14),rgba(255,255,255,.02) 70%)}
.guide-credit{font-size:12.5px;color:#8c93ad;margin-top:26px;max-width:68ch}
.story.guide .body>p.guide-credit{font-size:12.5px;line-height:1.5;color:#8c93ad}
/* Guides typography = Magazine Article sample B, with the newsletter's heading font DM Serif Display
   (user, Nov 22, 2026: "Use B for Guides, use the heading from the Newsletter ... just the fonts and writing
   style, don't change the backdrop designs"). Fonts and text only; backgrounds, cards and colours of the
   boxes are unchanged. */
.story.guide .story-kicker{font-family:Inter,system-ui,sans-serif;font-weight:600;font-size:11.5px;letter-spacing:.2em}
.story.guide h1{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-stretch:normal;font-size:clamp(34px,5vw,58px);line-height:1.06;letter-spacing:-.01em}
.story.guide .lead{font-family:"DM Serif Display",Georgia,serif;font-style:italic;font-size:clamp(19px,1.9vw,23px);line-height:1.45}
.story.guide .body{font-family:Inter,system-ui,sans-serif}
.story.guide .body>p{font-size:17px;line-height:1.8}
.story.guide .body>p:first-of-type::first-letter{font-family:"DM Serif Display",Georgia,serif;float:left;font-size:66px;line-height:.86;margin:4px 10px 0 0;color:#ffd23f}
.story:not(.guide) .body{max-width:68ch}
.story:not(.guide) .body>p{line-height:1.8}
.story.guide .body h2{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-stretch:normal;font-size:clamp(26px,2.8vw,32px);letter-spacing:-.005em;line-height:1.15}
.story.guide .body h3{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:23px;line-height:1.2}
.story.guide .body li{font-size:16.5px;line-height:1.7}
.story.guide .body blockquote{border-left:3px solid #ffd23f;margin:1.6em 0;padding:2px 0 2px 20px;font-family:"DM Serif Display",Georgia,serif;font-style:italic;font-size:21px;line-height:1.5}
.story.guide .guide-products b,.story.guide .more h2{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-stretch:normal}
.story.guide .guide-table table{font-family:Inter,system-ui,sans-serif}
.story.guide .src{font-family:Inter,system-ui,sans-serif;font-style:italic}
</style>"""
extra_css = extra_css + '\n' + guide_css
guides_strip = ''   # guides moved to their own page, guides.html (nav button "Guides", Nov 22, 2026)
header = header + '\n\n' + site_parts.navbar(src, 'news.html')
footer = site_parts.newsletter_section(src) + '\n' + footer + '\n\n' + site_parts.newsletter_script(src)
body = f'''{header}

<main>
  <section class="wrap news" aria-labelledby="news-h">
    <div class="sheet-head">
      <div class="sheet-title">
  <h2 id="news-h">News Headlines</h2>
  <p>All the latest trading card game news, newest first. Pick a game, then tap a story to read it and watch the clip.</p>
      </div>
      <label class="game-pick"><span class="mono">Game</span><select id="gameFilter" aria-label="Filter headlines by game">{"".join(chips)}</select></label>
    </div>
    <div class="gd">
      <div class="mw-top">
        <span class="mono mw-label" style="color:#ffd23f"><i style="background:#ffd23f;box-shadow:0 0 10px #ffd23f"></i><span>Headlines</span></span>
        <span class="mono news-count" id="newsCount">{len(shown)} stories</span>
        <span class="mono mw-upd" id="newsRange">{first.strftime('%b')} {first.day} – {last.strftime('%b')} {last.day}, {last.year}</span>
      </div>
      <ol class="news-grid" id="newsGrid">
{chr(10).join(tiles)}
      </ol>
    </div>
  </section>
  {guides_strip}
</main>

{footer}
'''

js = r'''<script>
(function(){
  const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('.cover').forEach(cov=>{const ch=cov.querySelector('.cover-holo');if(reduce||!ch)return;
    cov.addEventListener('pointermove',e=>{const r=cov.getBoundingClientRect();cov.classList.add('hover');
      ch.style.setProperty('--hx',((e.clientX-r.left)/r.width*100).toFixed(1)+'%');ch.style.setProperty('--hy',((e.clientY-r.top)/r.height*100).toFixed(1)+'%')});
    cov.addEventListener('pointerleave',()=>{cov.classList.remove('hover');ch.style.removeProperty('--hx');ch.style.removeProperty('--hy')})});
  /* game filter */
  const sel=document.getElementById('gameFilter'),tiles=[...document.querySelectorAll('.news-tile')],cnt=document.getElementById('newsCount');
  /* tapping a headline box (or its triangle) drops the summary down; the link at the bottom opens the story (Nov 30, 2026) */
  function setO(li,o){li.classList.toggle('open',o);const b=li.querySelector('.t-drop');if(b){b.setAttribute('aria-expanded',String(o));b.setAttribute('aria-label',o?'Hide summary':'Show summary')}}
  function tog(li){setO(li,!li.classList.contains('open'))}
  /* masonry (Dec 3, 2026): each column stacks on its own, so an open box only pushes down the boxes under it; 14px between boxes as before */
  const grid=document.getElementById('newsGrid'),GAP=14,phone=matchMedia('(max-width:560px)');
  function cols(){return getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length}
  function lay(){if(!grid)return;const vis=tiles.filter(t=>t.offsetParent);
    if(phone.matches){grid.classList.remove('mason');tiles.forEach(t=>{t.style.gridColumn='';t.style.gridRowEnd=''});return}
    grid.classList.add('mason');const n=cols(),wide=innerWidth>=640;let i=0;
    vis.forEach(t=>{if(t.classList.contains('lead')&&wide){t.style.gridColumn='1/-1'}else{t.style.gridColumn=String(i%n+1);i++}
      t.style.gridRowEnd='span '+(Math.ceil(t.getBoundingClientRect().height)+GAP)})}
  let lr=0;function relay(){if(!lr)lr=requestAnimationFrame(()=>{lr=0;lay()})}
  /* the first row of boxes starts open (one box on phones) */
  function firstRow(){const vis=tiles.filter(t=>t.offsetParent&&!t.classList.contains('lead'));const n=phone.matches?1:(grid?cols():1);vis.forEach((t,i)=>setO(t,i<n))}
  firstRow();lay();
  if('ResizeObserver' in window){const ro=new ResizeObserver(relay);tiles.forEach(t=>ro.observe(t))}
  addEventListener('resize',relay);if(document.fonts)document.fonts.ready.then(relay);addEventListener('load',relay);
  document.querySelectorAll('.t-drop').forEach(b=>b.addEventListener('click',()=>tog(b.closest('.news-tile'))));
  document.querySelectorAll('.news-tile:not(.lead) .t-link').forEach(a=>a.addEventListener('click',ev=>{ev.preventDefault();tog(a.closest('.news-tile'))}));
  if(sel)sel.addEventListener('change',()=>{const g=sel.value;
    tiles.forEach(t=>{const ok=g==='all'||t.dataset.game===g;t.hidden=!ok});count();lay()});
  /* count and date range of the boxes actually showing (35 on desktop, 25 on phones) */
  const rng=document.getElementById('newsRange'),M=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  function count(){if(!cnt)return;const v=tiles.filter(t=>t.offsetParent);cnt.textContent=v.length+(v.length===1?' story':' stories');
    const d=v.map(t=>t.querySelector('time').getAttribute('datetime').slice(0,10)).sort();if(rng&&d.length){const a=d[0].split('-'),b=d[d.length-1].split('-');
      rng.textContent=M[+a[1]-1]+' '+(+a[2])+' – '+M[+b[1]-1]+' '+(+b[2])+', '+b[0]}}
  count();addEventListener('resize',count);
__COVER__})();
</script>'''.replace('__COVER__', cover_js)

out = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
       '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
       + head + style + '\n' + extra_css + '\n</head>\n<body>\n' + body + '\n' + scrolltop + '\n' + js + '\n</body>\n</html>\n')
(root/'news.html').write_text(out)
print('news.html', len(out), 'bytes,', len(news), 'stories')
# ---------- one page per story (Nov 3, 2026): news-YYYY-MM-DD-<slug>.html ----------
SITE = 'https://1cardz.news/'
try:
    posts = {p['when']: p for p in json.loads((root/'tools'/'posts.json').read_text())}
except Exception:
    posts = {}
def iso(w):
    return w + ':00+08:00'
story_css = """<style>
/* story page */
.story .crumbs{font-family:var(--f-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#8c93ad;margin:0 0 14px}
.story .crumbs a{color:#c9cfe4;text-decoration:none}.story .crumbs a:hover{color:#fff}
.story-card{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,300px);gap:clamp(18px,3vw,40px);align-items:start;padding:clamp(18px,3vw,36px);position:relative;z-index:4}
.story-card.noclip{grid-template-columns:minmax(0,1fr)}
.story-kicker{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-family:var(--f-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#8c93ad;margin:0 0 12px}
.story-kicker .mw-game{background:var(--c);color:#12162b}
.story h1{font-family:var(--f-display);font-weight:800;font-stretch:80%;font-size:clamp(32px,4.6vw,58px);line-height:1;color:#fff;margin:0 0 30px;text-wrap:balance}
.story .lead{font-size:clamp(17px,1.7vw,21px);line-height:1.55;color:#dfe3f2;margin:0 0 14px;max-width:62ch}
.story .quip{font-style:italic;color:#c9cfe4;margin:0 0 14px}
.story .src{color:#8c93ad;font-size:14px;margin:0 0 18px}
.story .details{margin:4px 0 20px;max-width:62ch;padding:16px 18px;border-radius:12px;background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.02));box-shadow:inset 0 0 0 1px rgba(124,243,255,.28)}
.story .details h2{font-family:var(--f-mono);font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#7cf3ff;margin:0 0 10px;font-weight:700}
.story .details ul{margin:0 0 12px;padding-left:20px;color:#dfe3f2;line-height:1.55;font-size:16px}
.story .details li{margin:0 0 6px}
.story .details .why{margin:0;color:#ffd23f;font-size:15px;line-height:1.5}
.story .details .why b{color:#fff}
.story .src a{color:#7cf3ff}
.story .actions{display:flex;flex-wrap:wrap;gap:10px}
.story .body{max-width:62ch;margin:0 0 18px}
.story .body p{font-size:17px;line-height:1.65;color:#dfe3f2;margin:0 0 14px}
.story .specs{width:100%;max-width:62ch;border-collapse:collapse;margin:4px 0 20px;font-size:15px;border-radius:12px;overflow:hidden;box-shadow:inset 0 0 0 1px rgba(124,243,255,.28);background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.02))}
.story .specs caption{caption-side:top;text-align:left;font-family:var(--f-mono);font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#7cf3ff;font-weight:700;padding:0 0 8px}
.story .specs th,.story .specs td{text-align:left;padding:10px 14px;border-top:1px solid rgba(255,255,255,.08);vertical-align:top}
.story .specs tr:first-child th,.story .specs tr:first-child td{border-top:0}
.story .specs th{width:38%;font-family:var(--f-mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#8c93ad;font-weight:500}
.story .specs td{color:#fff}
.story-media{align-self:start;position:sticky;top:20px}
.story-media-m{display:none;margin:0 0 22px}
.story-video{display:block;border:0;width:100%;aspect-ratio:9/16;border-radius:14px;background:#05040b;box-shadow:0 0 0 1px rgba(124,243,255,.5),0 0 22px rgba(124,243,255,.25),0 18px 40px rgba(0,0,0,.45);object-fit:cover}
.more{margin-top:clamp(22px,3vw,34px)}
.more h2{font-family:var(--f-display);font-weight:800;font-stretch:80%;text-transform:uppercase;font-size:clamp(26px,3vw,36px);color:#fff;margin:0 0 30px}
.more ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.more li a{display:block;height:100%;border-radius:12px;padding:14px 16px;text-decoration:none;color:#fff;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));box-shadow:inset 0 0 0 1px rgba(255,255,255,.13)}
.more li a:hover{box-shadow:inset 0 0 0 1px rgba(255,255,255,.3)}
.more li .g{display:block;font-family:var(--f-mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#8c93ad;margin-bottom:6px}
.more li b{font-family:var(--f-display);font-weight:700;font-stretch:88%;font-size:19px;line-height:1.15}
@media (max-width:760px){.story-card{grid-template-columns:minmax(0,1fr)}.story-media{display:none}.story-media-m{display:block}.story-video{max-width:300px;margin:0 auto}}
</style>"""
s_header = header.replace('<h1 class="foil">', '<div class="foil h1x">', 1)
s_header = re.sub(r'(<div class="foil h1x">.*?)</h1>', r'\1</div>', s_header, count=1, flags=re.S)
def seo_title(t):
    """<title>: keep the brand suffix only when the whole thing fits Google's ~65 characters (audit, Nov 22)."""
    return f'{t} | 1Cardz.news' if len(t) <= 50 else t

def meta_desc(d, limit=160):
    """Meta description: at most ~160 characters, cut at a sentence end, else at a word, with an ellipsis."""
    d = ' '.join(d.split())
    if len(d) <= limit:
        return d
    cut = d[:limit]
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s)', cut)]
    if ends and ends[-1] >= 70:
        return cut[:ends[-1]]
    return cut[:cut.rstrip().rfind(' ')].rstrip(',;:') + '…'

made = []
for k, (n, p) in enumerate(site_parts.story_items(news, list(posts.values()))):
    url = story_url(n)
    title = n['title']; desc = n['summary']; mdesc = meta_desc(desc)
    img = SITE + f"img/{p['clip']}.jpg" if p else SITE + 'img/og-1cardz.jpg'
    c = GC.get(n['game'], '#7cf3ff')
    more = [m for m in news if m is not n][:6]
    more_html = ''.join(f'<li><a href="{story_url(m)}"><span class="g">{e(m["game"])} · {when(m["when"])}</span><b>{e(m["title"])}</b></a></li>' for m in more)
    clip_html = ''
    yt = (p or {}).get('yt')
    if p and yt:      # Nov 16: the YouTube Short itself, so Google visitors add YouTube views
        clip_html = (f'<iframe class="story-video" src="https://www.youtube-nocookie.com/embed/{e(yt)}?rel=0&amp;playsinline=1" loading="lazy" '
                     f'title="YouTube Short: {e(title)}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
                     f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>')
    elif p:
        clip_html = (f'<video class="story-video" controls playsinline preload="none" poster="img/{p["clip"]}.jpg{('?v=' + str(p['post_id'])) if p.get('post_id') else ''}" src="img/{p["clip"]}.mp4{('?v=' + str(p['post_id'])) if p.get('post_id') else ''}" '
                     f'aria-label="News clip with {e(p["host"])}: {e(title)}"></video>')
    host = f' · With {e(p["host"])}' if p else ''
    d = n.get('details') or {}
    details_html = ''
    if d.get('facts') or d.get('why'):
        lis = ''.join(f'<li>{e(f)}</li>' for f in d.get('facts', []))
        why = f'<p class="why"><b>Why it matters:</b> {e(d["why"])}</p>' if d.get('why') else ''
        details_html = f'<section class="details" aria-label="The details"><h2>The details</h2>{"<ul>"+lis+"</ul>" if lis else ""}{why}</section>'
    art = [t for t in (n.get('article') or []) if str(t).strip()]
    art_html = ''.join(f'<p>{e(t)}</p>' for t in art)
    if art:
        art_html = f'<div class="body">{art_html}</div>'
        # Nov 22, 2026 (user): every story page keeps the "The details" box (facts + why it matters), article or not
    specs = [r for r in (n.get('specs') or []) if isinstance(r, (list, tuple)) and len(r) == 2]
    specs_html = ''
    if specs:
        specs_html = ('<table class="specs"><caption>At a glance</caption><tbody>' +
                      ''.join(f'<tr><th scope="row">{e(a)}</th><td>{e(b)}</td></tr>' for a, b in specs) + '</tbody></table>')
    links = [u for u in (n.get('links') or []) if str(u).startswith('https://')]
    # No external links on the site (user rule, Nov 16, 2026): the source is named in plain text.
    # details.url and "links" are kept in news.json only as an internal record.
    src_html = e(n['source'])
    # Nov 30, 2026: link every story to the guides (same game first) so Google finds them
    _rg = [g for g in guides if g.get('game') == n['game']] + [g for g in guides if g.get('game') != n['game']]
    guides_html = ''.join(f'<li><a href="{g["slug"]}"><span class="g">Guide · {e(g["game"])}</span><b>{e(g["title"].rsplit(": ",1)[0])}</b></a></li>' for g in _rg[:3])
    guides_box = f'<div class="more more-guides"><h2>{"Guides for " + e(n["game"]) if _rg and _rg[0].get("game") == n["game"] else "Guides"}</h2><ul>{guides_html}</ul></div>' if guides_html else ''
    article = f"""
<main>
  <section class="wrap story">
    <p class="crumbs"><a href="index.html">Home</a> › <a href="news.html">Headlines</a> › {e(n['game'])}</p>
    <article class="gd" style="--c:{c}">
      <div class="story-card{'' if p else ' noclip'}">
        <div>
          <p class="story-kicker"><span class="mw-game">{e(n['game'])}</span><time datetime="{iso(n['when'])}">{when(n['when'])}</time>{host}</p>
          <h1>{e(title)}</h1>
          {f'<div class="story-media-m">{clip_html}</div>' if clip_html else ''}
          <p class="lead{'' if art else ' dropcap'}">{e(desc)}</p>
          {art_html}
          {specs_html}
          {f'<p class="quip">{e(p.get("quip",""))}</p>' if p and p.get('quip') else ''}
          {details_html}
          <p class="src">Source: {src_html}</p>
          <div class="actions"><a class="btn" href="news.html">All headlines</a>{'<a class="btn ghost" href="archive.html">Watch more clips</a>' if p else ''}</div>
        </div>
        {f'<div class="story-media">{clip_html}</div>' if clip_html else ''}
      </div>
    </article>
    {guides_box}
    <div class="more">
      <h2>More headlines</h2>
      <ul>{more_html}</ul>
    </div>
  </section>
</main>
"""
    ld = {'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': title[:110], 'description': desc,
          'datePublished': iso(n['when']), 'dateModified': iso(n['when']), 'image': [img], 'url': SITE + url,
          'mainEntityOfPage': SITE + url, 'articleSection': n['game'],
          'author': {'@type': 'Organization', 'name': '1Cardz.news', 'url': SITE},
          'publisher': {'@type': 'NewsMediaOrganization', 'name': '1Cardz.news', 'url': SITE,
                        'logo': {'@type': 'ImageObject', 'url': SITE + 'img/icon-512.png', 'width': 512, 'height': 512}}}
    crumbs = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE},
        {'@type': 'ListItem', 'position': 2, 'name': 'Headlines', 'item': SITE + 'news.html'},
        {'@type': 'ListItem', 'position': 3, 'name': title, 'item': SITE + url}]}
    if art:
        ld['articleBody'] = ' '.join(art); ld['wordCount'] = sum(len(t.split()) for t in art)
    if p:
        ld['video'] = {'@type': 'VideoObject', 'name': title, 'description': p.get('blurb') or desc, 'thumbnailUrl': img,
                       'uploadDate': iso(n['when']), 'contentUrl': SITE + f"img/{p['clip']}.mp4",
                       'embedUrl': f"https://www.youtube.com/embed/{p['yt']}" if p.get('yt') else SITE + url}
        if p.get('yt'):
            ld['video']['url'] = f"https://www.youtube.com/shorts/{p['yt']}"
    q = lambda t: html.escape(t, quote=True)
    seo = '\n'.join([
        '<!--seo-->',
        '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">',
        '<meta name="theme-color" content="#0b1030">',
        '<link rel="icon" type="image/png" sizes="32x32" href="img/favicon-32.png">',
        '<link rel="icon" type="image/png" sizes="192x192" href="img/icon-192.png">',
        '<link rel="apple-touch-icon" href="img/apple-touch-icon.png">',
        '<meta property="og:type" content="article">', '<meta property="og:site_name" content="1Cardz.news">',
        f'<meta property="og:title" content="{q(title)}">', f'<meta property="og:description" content="{q(mdesc)}">',
        f'<meta property="og:url" content="{SITE + url}">', f'<meta property="og:image" content="{img}">',
        f'<meta property="article:published_time" content="{iso(n["when"])}">', f'<meta property="article:section" content="{q(n["game"])}">',
        '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{q(title)}">',
        f'<meta name="twitter:description" content="{q(mdesc)}">', f'<meta name="twitter:image" content="{img}">',
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>',
        '<script type="application/ld+json">' + json.dumps(crumbs, ensure_ascii=False).replace('</', '<\\/') + '</script>',
        '<!--/seo-->'])
    shead = re.sub(r'<title>.*?</title>', lambda m: f'<title>{q(seo_title(title))}</title>', head)
    shead = shead.replace('href="https://1cardz.news/news.html"', f'href="{SITE + url}"')
    shead = re.sub(r'<meta name="description"[^>]*>', lambda m: f'<meta name="description" content="{q(mdesc)}">', shead)
    page = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + shead + style + '\n' + extra_css + '\n' + story_css + '\n' + seo + '\n</head>\n<body>\n'
            + s_header + '\n' + article + '\n' + footer + '\n' + scrolltop + '\n' + js + '\n</body>\n</html>\n')
    (root/url).write_text(page); made.append(url)
print(len(made), 'story pages')
# stage new story pages so the daily run's "git commit -am" includes them
if (root/'.git').exists() and made:
    try:
        import subprocess
        subprocess.run(['git', 'add', '--'] + made, cwd=root, timeout=60)
    except Exception as _e:
        print('git add skipped:', _e)

# ---------- one page per guide (Nov 21, 2026) + the Guides page, guides.html (Nov 22, 2026) ----------
g_made = []
_ni = '<p>Your daily pull of trading card game news.</p>'
_gi = '<p>Your daily pull of trading card game news.</p>'
g_header = s_header.replace(site_parts.navbar(src, 'news.html'), site_parts.navbar(src, 'guides.html')).replace(_ni, _gi)
for g in guides:
    frag_p = root/'tools'/g['fragment']
    if not frag_p.exists():
        continue
    url = g['slug']; title = g['title']; desc = g.get('description') or g['summary']; mdesc = meta_desc(desc)
    img = SITE + g['image'] if g.get('image') else SITE + 'img/og-1cardz.jpg'
    c = GC.get(g['game'], '#7cf3ff')
    upd = datetime.datetime.fromisoformat(g['updated'])
    more_html = ''.join(f'<li><a href="{story_url(m)}"><span class="g">{e(m["game"])} · {when(m["when"])}</span><b>{e(m["title"])}</b></a></li>'
                        for m in [m for m in news if m['game'] == g['game']][:6] or news[:6])
    article = f"""
<main>
  <section class="wrap story guide">
    <p class="crumbs"><a href="index.html">Home</a> › <a href="guides.html">Guides</a> › {e(g["game"])}</p>
    <article class="gd" style="--c:{c}">
      <div class="story-card noclip">
        <div>
          <p class="story-kicker"><span class="mw-game">{e(g['game'])}</span><span>Guide</span><time datetime="{iso(g['updated'])}">Updated {upd.strftime('%B')} {upd.day}, {upd.year}</time></p>
          <h1>{e(title)}</h1>
          <p class="lead">{e(g['summary'])}</p>
          <div class="body">{frag_p.read_text()}</div>
          <p class="src">Source: {e(g['source'])}</p>
          <div class="actions"><a class="btn" href="guides.html">All guides</a><a class="btn ghost" href="news.html">Latest headlines</a></div>
        </div>
      </div>
    </article>
    <div class="more">
      <h2>More {e(g['game'])} news</h2>
      <ul>{more_html}</ul>
    </div>
  </section>
</main>
"""
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': title[:110], 'description': desc,
          'datePublished': iso(g['published']), 'dateModified': iso(g['updated']), 'image': [img], 'url': SITE + url,
          'mainEntityOfPage': SITE + url, 'articleSection': g['game'],
          'author': {'@type': 'Organization', 'name': '1Cardz.news', 'url': SITE},
          'publisher': {'@type': 'NewsMediaOrganization', 'name': '1Cardz.news', 'url': SITE,
                        'logo': {'@type': 'ImageObject', 'url': SITE + 'img/icon-512.png', 'width': 512, 'height': 512}}}
    crumbs = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE},
        {'@type': 'ListItem', 'position': 2, 'name': 'Guides', 'item': SITE + 'guides.html'},
        {'@type': 'ListItem', 'position': 3, 'name': title, 'item': SITE + url}]}
    q = lambda t: html.escape(t, quote=True)
    seo = '\n'.join([
        '<!--seo-->',
        '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">',
        '<meta name="theme-color" content="#0b1030">',
        '<link rel="icon" type="image/png" sizes="32x32" href="img/favicon-32.png">',
        '<link rel="icon" type="image/png" sizes="192x192" href="img/icon-192.png">',
        '<link rel="apple-touch-icon" href="img/apple-touch-icon.png">',
        '<meta property="og:type" content="article">', '<meta property="og:site_name" content="1Cardz.news">',
        f'<meta property="og:title" content="{q(title)}">', f'<meta property="og:description" content="{q(mdesc)}">',
        f'<meta property="og:url" content="{SITE + url}">', f'<meta property="og:image" content="{img}">',
        f'<meta property="article:published_time" content="{iso(g["published"])}">', f'<meta property="article:modified_time" content="{iso(g["updated"])}">',
        f'<meta property="article:section" content="{q(g["game"])}">',
        '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{q(title)}">',
        f'<meta name="twitter:description" content="{q(mdesc)}">', f'<meta name="twitter:image" content="{img}">',
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>',
        '<script type="application/ld+json">' + json.dumps(crumbs, ensure_ascii=False).replace('</', '<\\/') + '</script>',
        '<!--/seo-->'])
    shead = re.sub(r'<title>.*?</title>', lambda m: f'<title>{q(seo_title(g.get("seo_title") or title))}</title>', head)
    shead = shead.replace('href="https://1cardz.news/news.html"', f'href="{SITE + url}"')
    shead = re.sub(r'<meta name="description"[^>]*>', lambda m: f'<meta name="description" content="{q(mdesc)}">', shead)
    page = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + shead + style + '\n' + extra_css + '\n' + story_css + '\n' + seo + '\n</head>\n<body>\n'
            + g_header + '\n' + article + '\n' + footer + '\n' + scrolltop + '\n' + js + '\n</body>\n</html>\n')
    (root/url).write_text(page); g_made.append(url)
# Guide cards (Home strip + guides.html share one style, Dec 7, 2026)
def _gtext(g):
    # opening paragraphs of the guide page (no charts / figures / very short lines) for the rolling text
    try:
        t = (root/'tools'/g['fragment']).read_text()
    except Exception:
        return ''
    t = re.sub(r'<(figure|svg|table|nav|aside)\b.*?</\1>', ' ', t, flags=re.S | re.I)
    ps = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip() for x in re.findall(r'<p\b[^>]*>(.*?)</p>', t, re.S)]
    return ' '.join([x for x in ps if len(x) > 70][:4])
def _gcard(k, g):
    _gt = _gtext(g)
    _ga = (f'<span class="gs-art" style="--rd:{max(14, round(len(_gt)/14))}s"><span class="gs-roll"><span>{e(_gt)}</span><span aria-hidden="true">{e(_gt)}</span></span></span>' if _gt else '')
    _up = (g.get("updated") or g["published"])
    return (f'<li class="gs-tile" style="--c:{GC.get(g["game"], "#7cf3ff")}"><a class="gs-link" href="{g["slug"]}"><span class="gs-pic"><img src="{g.get("image","img/guide-default.png")}" alt="" width="1200" height="520" loading="lazy" decoding="async"></span>'
            f'<span class="gs-trow"><b>{e(g["title"].rsplit(": ",1)[0])}</b><span class="gs-g gs-g2">{e(g["game"])}</span></span></a>'
            f'<div class="gs-body"><span class="gs-meta"><span class="gs-g">{e(g["game"])}</span>'
            f'<time datetime="{e(_up)}:00+08:00">Updated {datetime.datetime.strptime(_up[:10], "%Y-%m-%d").strftime("%b %-d, %Y")}</time></span>'
            f'<span class="gs-sum" id="gss{k}">{e(g.get("summary") or g.get("description",""))}</span>{_ga}</div>'
            f'<button type="button" class="gs-drop" aria-expanded="false" aria-controls="gss{k}" aria-label="Show more"></button>'
            f'<a class="gs-go" href="{g["slug"]}">Read the guide ›</a></li>')
_GSJS = "<script>(function(){const L=[...document.querySelectorAll('.gstrip .gs-tile')];if(!L.length)return;const set=(li,o)=>{li.classList.toggle('open',o);const b=li.querySelector('.gs-drop');b.setAttribute('aria-expanded',String(o));b.setAttribute('aria-label',o?'Show less':'Show more')};L.forEach((li,i)=>{set(li,i===0);const t=()=>set(li,!li.classList.contains('open'));li.querySelector('.gs-drop').addEventListener('click',t);li.querySelector('.gs-body').addEventListener('click',t)})})();</script>"
_GS_CSS = (
    '.gstrip{margin-top:clamp(28px,4vw,48px)}.gstrip .gs-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:0 0 18px}'
    '.gstrip h2{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:clamp(28px,3.4vw,40px);color:#fff;margin:0}'
    '.gstrip .gs-all{font-family:var(--f-mono,monospace);font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#ffd23f;text-decoration:none}'
    '.gstrip ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}'
    '@media (min-width:561px){.gstrip ul{grid-template-columns:repeat(3,minmax(0,1fr))}}'
    '.gstrip ul{align-items:start}.gstrip .gs-tile{position:relative;display:flex;flex-direction:column;border-radius:14px;overflow:hidden;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 10px 24px rgba(0,0,0,.3)}.gstrip .gs-link{display:block;text-decoration:none;color:#fff}'
    '.gstrip .gs-tile:hover{box-shadow:inset 0 0 0 1px rgba(255,255,255,.32),0 10px 24px rgba(0,0,0,.3)}'
    '.gstrip img{display:block;width:100%;height:auto;aspect-ratio:1200/520;object-fit:cover}'
    '.gstrip .gs-link b{display:block;font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:20px;line-height:1.2;margin:12px 14px 8px}'
    '.gstrip .gs-body{display:flex;flex-direction:column;gap:7px;padding:0 14px 26px;cursor:pointer}'
    '.gstrip .gs-meta{display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap}'
    '.gstrip .gs-sum{display:block;color:#cfd4e6;font-size:14px;line-height:1.5;max-height:calc(1.5em * 2.7);overflow:hidden;-webkit-mask-image:linear-gradient(180deg,#000 calc(100% - 1.5em),transparent);mask-image:linear-gradient(180deg,#000 calc(100% - 1.5em),transparent)}'
    '.gstrip .gs-sum::first-letter{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:23px;line-height:.8;margin:0 1px 0 0;color:var(--c)}'
    '.gstrip .gs-tile.open .gs-sum{max-height:none;-webkit-mask-image:none;mask-image:none}'
    '.gstrip .gs-art{display:none}.gstrip .gs-tile.open .gs-art{display:block;color:#aeb4c8;font-size:13px;line-height:1.45;height:calc(1.45em * 5.04);overflow:hidden;-webkit-mask-image:linear-gradient(180deg,transparent,#000 1.1em,#000 calc(100% - 1.2em),transparent);mask-image:linear-gradient(180deg,transparent,#000 1.1em,#000 calc(100% - 1.2em),transparent)}'
    '.gstrip .gs-roll{display:block;animation:gsRoll var(--rd,20s) linear infinite}.gstrip .gs-roll>span{display:block;padding:.6em 0}@keyframes gsRoll{from{transform:translateY(0)}to{transform:translateY(-50%)}}'
    '.gstrip .gs-drop{position:absolute;right:4px;bottom:2px;z-index:3;width:30px;height:26px;padding:0;border:0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent}'
    '.gstrip .gs-drop::before{content:"";position:absolute;left:50%;top:50%;width:0;height:0;border-left:5.1px solid transparent;border-right:5.1px solid transparent;border-top:6.4px solid var(--c);transform:translate(-50%,-35%);filter:drop-shadow(0 0 3px var(--c)) drop-shadow(0 0 7px var(--c));animation:gsTri 2.2s ease-in-out infinite;transition:transform .25s}'
    '.gstrip .gs-tile.open .gs-drop{bottom:40px}.gstrip .gs-tile.open .gs-drop::before{transform:translate(-50%,-65%) rotate(180deg)}@keyframes gsTri{0%,100%{opacity:.75}50%{opacity:1}}'
    '.gstrip .gs-drop:focus-visible{outline:2px solid var(--c);outline-offset:-2px;border-radius:6px}'
    '.gstrip .gs-go{display:none}.gstrip .gs-tile.open .gs-go{display:block;padding:10px 12px 11px;border-top:1px solid color-mix(in srgb,var(--c) 45%,transparent);font-family:var(--f-mono,monospace);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--c);text-decoration:none;text-align:center}'
    '.gstrip .gs-tile.open .gs-go:hover{text-decoration:underline}.gstrip .gs-tile.open .gs-body{padding-bottom:10px}'
    '@media (prefers-reduced-motion:reduce){.gstrip .gs-roll{animation:none}.gstrip .gs-roll>span+span{display:none}.gstrip .gs-drop::before{animation:none;transition:none}}'
    '.gstrip .gs-g{font-family:var(--f-mono,monospace);font-size:11px;letter-spacing:.06em;text-transform:uppercase;background:var(--c);color:#12162b;border-radius:999px;padding:2px 9px;position:relative;overflow:hidden;isolation:isolate;box-shadow:0 0 10px color-mix(in srgb,var(--c) 70%,transparent);animation:gsTagGlow 2.4s ease-in-out infinite}'
    '.gstrip .gs-g::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(105deg,transparent 30%,rgba(255,255,255,.85) 50%,transparent 70%);background-size:250% 100%;animation:gsTagRun 2.4s linear infinite}'
    '.gstrip li:nth-child(2) .gs-g,.gstrip li:nth-child(2) .gs-g::after{animation-delay:-.8s}.gstrip li:nth-child(3) .gs-g,.gstrip li:nth-child(3) .gs-g::after{animation-delay:-1.6s}'
    '@keyframes gsTagRun{from{background-position:150% 0}to{background-position:-100% 0}}@keyframes gsTagGlow{0%,100%{box-shadow:0 0 6px color-mix(in srgb,var(--c) 55%,transparent)}50%{box-shadow:0 0 16px var(--c)}}'
    '@media (prefers-reduced-motion:reduce){.gstrip .gs-g,.gstrip .gs-g::after{animation:none}}'
    '.gstrip .gs-meta time{font-family:var(--f-mono,monospace);font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#8c93ad}'
    # frame in the story colour (user, Dec 7, 2026)
    '.gstrip .gs-tile{box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--c) 60%,transparent),0 10px 24px rgba(0,0,0,.3)}.gstrip .gs-tile:hover{box-shadow:inset 0 0 0 1px var(--c),0 0 14px color-mix(in srgb,var(--c) 35%,transparent),0 10px 24px rgba(0,0,0,.3)}'
    # every screen size, Home strip and Guides page (user, Dec 7, 2026): tag on the title line, no date, tighter, lower part 20% shorter
    '.gstrip .gs-trow{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:9px 14px 5px}.gstrip .gs-trow b{margin:0;min-width:0}.gstrip .gs-g2{display:inline-block;flex:none}.gstrip .gs-meta{display:none}.gstrip .gs-body{gap:4px;padding-bottom:20px}.gstrip .gs-sum{max-height:calc(1.5em * 3)}.gstrip .gs-tile.open .gs-art{height:calc(1.45em * 6.5)}.gstrip .gs-sum,.gstrip .gs-tile.open .gs-sum{max-height:calc(1.5em * 3);-webkit-mask-image:linear-gradient(180deg,#000 calc(100% - .7em),transparent);mask-image:linear-gradient(180deg,#000 calc(100% - .7em),transparent)}.gstrip .gs-tile.open .gs-body{padding-bottom:6px}.gstrip .gs-tile.open .gs-go{padding:8px 12px 9px}.gstrip .gs-tile.open .gs-drop{bottom:36px}'
    # the guide image has a blue frame drawn in it: cover it with a frame in the story colour (user, Dec 7, 2026)
    '.gstrip .gs-pic{position:relative;display:block;container-type:inline-size}.gstrip .gs-pic::before{content:"";position:absolute;inset:.36cqw;border:.78cqw solid #0f172f;border-radius:2.25cqw;pointer-events:none}.gstrip .gs-pic::after{content:"";position:absolute;inset:.44cqw;padding:.624cqw;border-radius:2.15cqw;pointer-events:none;background:linear-gradient(150deg,color-mix(in srgb,var(--c) 45%,#fff) 0%,var(--c) 28%,color-mix(in srgb,var(--c) 78%,#000) 62%,color-mix(in srgb,var(--c) 55%,#000) 100%);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0)}')

# the Guides page (guides.html): every guide, newest first
def _gd(g):
    d = datetime.datetime.fromisoformat(g['updated'])
    return f"{d.strftime('%b')} {d.day}, {d.year}"
cards = '\n'.join(
    f'<li><a href="{e(g["slug"])}">'
    + (f'<img src="{e(g["image"])}" alt="" loading="lazy" width="1200" height="520">' if g.get('image') else '')
    + f'<span class="g">{e(g["game"])} · Guide · Updated {_gd(g)}</span><b>{e(g["title"])}</b>'
    + f'<span class="s">{e(g["summary"])}</span><span class="r">Read the guide ›</span></a></li>'
    for g in guides)
gp_cards = '\n'.join(_gcard(k, g) for k, g in enumerate(guides))  # same boxes as the Home Guides strip (user, Dec 7, 2026)
gi_css = """<style>
""" + _GS_CSS + """
.gstrip.gpage{margin-top:0;padding:clamp(14px,2vw,22px);position:relative;z-index:4}
.gstrip.gpage ul{grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
.guides-grid{list-style:none;margin:0;padding:clamp(14px,2vw,22px);display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;position:relative;z-index:4}
.guides-grid a{display:flex;flex-direction:column;gap:8px;height:100%;border-radius:14px;padding:0 0 16px;overflow:hidden;text-decoration:none;color:#fff;background:linear-gradient(160deg,rgba(233,196,106,.14),rgba(255,255,255,.03));box-shadow:inset 0 0 0 1px rgba(233,196,106,.45),0 14px 30px rgba(0,0,0,.3);transition:transform .2s,box-shadow .2s}
.guides-grid a:hover{transform:translateY(-3px);box-shadow:inset 0 0 0 1px rgba(233,196,106,.9),0 20px 38px rgba(0,0,0,.42)}
.guides-grid img{display:block;width:100%;height:auto;aspect-ratio:1200/520;object-fit:cover}
.guides-grid .g,.guides-grid b,.guides-grid .s,.guides-grid .r{padding:0 16px}
.guides-grid .g{font-family:var(--f-mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--foil);margin-top:6px}
.guides-grid b{font-family:var(--f-display);font-weight:700;font-stretch:88%;font-size:24px;line-height:1.1}
.guides-grid .s{color:#cfd4e6;font-size:15px;line-height:1.5}
.guides-grid .r{margin-top:auto;font-family:var(--f-mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--foil)}
/* Guides typography (Nov 22, 2026): DM Serif Display titles, Inter text */
@media (max-width:560px){.sheet-title .gx{display:none}}
.guides-grid b{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-stretch:normal;font-size:25px;line-height:1.12}
.guides-grid .s{font-family:Inter,system-ui,sans-serif}
</style>"""
gi_head = re.sub(r'<title>.*?</title>', '<title>TCG Guides | 1Cardz.news</title>', head)
gi_head = gi_head.replace('href="https://1cardz.news/news.html"', 'href="https://1cardz.news/guides.html"')
gi_head = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="Starter decks, record sales and the cards everyone asks about, explained in plain English and updated as new sets land.">', gi_head)
gi_header = header.replace(site_parts.navbar(src, 'news.html'), site_parts.navbar(src, 'guides.html')).replace(_ni, _gi)
gi_body = f"""{gi_header}

<main>
  <section class="wrap news" aria-labelledby="guides-h">
    <div class="sheet-head">
      <div class="sheet-title">
  <h2 id="guides-h">Guides</h2>
  <p>Where to start, what to buy and which cards matter in every game<span class="gx">: starter decks, record sales and the cards everyone asks about</span>. Checked against official sources, kept up to date.</p>
      </div>
    </div>
    <div class="gd">
      <div class="mw-top">
        <span class="mono mw-label" style="color:#e9c46a"><i style="background:#e9c46a;box-shadow:0 0 10px #e9c46a"></i><span>Guides</span></span>
        <span class="mono news-count">{len(guides)} guide{'' if len(guides) == 1 else 's'}</span>
      </div>
      <div class="gstrip gpage"><ul>
{gp_cards}
      </ul></div>
    </div>
  </section>
</main>

{footer}
"""
gi_page = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
           + gi_head + style + '\n' + extra_css + '\n' + gi_css + '\n</head>\n<body>\n' + gi_body + '\n' + _GSJS + '\n' + scrolltop + '\n' + js + '\n</body>\n</html>\n')
(root/'guides.html').write_text(gi_page); g_made.append('guides.html')
print(len(g_made), 'guide pages (incl. guides.html)')
if (root/'.git').exists() and g_made:
    try:
        import subprocess
        subprocess.run(['git', 'add', '--'] + g_made, cwd=root, timeout=60)
    except Exception as _e:
        print('git add skipped:', _e)

# 404 page: GitHub Pages serves 404.html for any missing URL (audit, Nov 22)
nf_head = re.sub(r'<title>.*?</title>', '<title>Page not found | 1Cardz.news</title>', head)
nf_head = re.sub(r'<link rel="canonical"[^>]*>\n?', '', nf_head)
nf_head = re.sub(r'<meta name="robots"[^>]*>', '', nf_head)
nf_head = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="This page could not be found on 1Cardz.news.">', nf_head)
nf_head = '<base href="/">\n<meta name="robots" content="noindex">\n' + nf_head
nf_header = header.replace(site_parts.navbar(src, 'news.html'), site_parts.navbar(src, ''))
nf_body = f"""{nf_header}

<main>
  <section class="wrap news" aria-labelledby="nf-h">
    <div class="sheet-head">
      <div class="sheet-title">
  <h2 id="nf-h">Card not found</h2>
  <p>This page isn't in the binder. It may have moved, or the link has a typo.</p>
      </div>
    </div>
    <div class="actions" style="display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 40px">
      <a class="btn" href="index.html">Go to the homepage</a>
      <a class="btn ghost" href="news.html">Latest headlines</a>
      <a class="btn ghost" href="guides.html">Guides</a>
    </div>
  </section>
</main>

{footer}
"""
(root/'404.html').write_text('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    + nf_head + style + '\n' + extra_css + '\n' + story_css + '\n</head>\n<body>\n' + nf_body + '\n' + scrolltop + '\n' + js + '\n</body>\n</html>\n')

# ---------- Guides strip on the home page (Nov 30, 2026): newest guides, rebuilt with every run ----------
_ix = root/'index.html'
if _ix.exists() and guides:
    _cards = ''.join(_gcard(k, g) for k, g in enumerate(guides[:3]))
    _strip = ('<!--guides-strip--><section class="wrap gstrip" aria-labelledby="gs-h"><style>' + _GS_CSS +
              '</style><div class="gs-top"><h2 id="gs-h">Guides</h2><a class="gs-all" href="guides.html">All guides →</a></div>'
              f'<ul>{_cards}</ul>' + _GSJS + '</section><!--/guides-strip-->')
    _t = _ix.read_text()
    _t2 = re.sub(r'<!--guides-strip-->.*?<!--/guides-strip-->', lambda m: _strip, _t, flags=re.S)
    if _t2 != _t:
        _ix.write_text(_t2); print('home: guides strip updated')

# ---------- News Headlines strip on the home page (Dec 7, 2026, user): the 3 newest stories + a button to the Headlines page ----------
if _ix.exists():
    _ns = []
    # Dec 7, 2026 (user): don't repeat the 3 stories in the Home news box above (it shows the 3 newest clips from posts.json)
    _boxw = set(sorted(_pw, reverse=True)[:3])
    # Dec 7, 2026 (user): items only (stories with an official card/product image), no clip stills
    _nsl = [n for n in shown if n['when'] not in _boxw and n.get('image') and (root/n['image']).exists()][:3]
    for k, n in enumerate(_nsl):
        _p = _pw.get(n['when'])
        if n.get('image') and (root/n['image']).exists():
            _pic = f'<img class="prod" src="{e(n["image"])}" alt="{e(n.get("image_alt") or n["title"])}" loading="lazy" decoding="async">'
        elif _p and _p.get('clip') and (root/'img'/f"{_p['clip']}.jpg").exists():
            _pic = f'<img src="img/{_p["clip"]}.jpg" alt="{e(n["game"] + " news: " + n["title"])}" width="400" height="711" loading="lazy" decoding="async">'
        else:
            _pic = f'<span class="ns-noimg">{e(n["game"])}</span>'
        _at = " ".join((n.get("article") or [])[1:4])  # skip paragraph 1: it repeats the summary (user, Dec 7, 2026)
        _art = (f'<span class="ns-art" style="--rd:{max(14, round(len(_at)/14))}s"><span class="ns-roll"><span>{e(_at)}</span><span aria-hidden="true">{e(_at)}</span></span></span>' if _at else '')
        _ns.append(f'<li class="ns-tile" style="--c:{GC.get(n["game"], "#7cf3ff")}"><a class="ns-link" href="{story_url(n)}"><span class="ns-pic">{_pic}</span><span class="ns-txt">'
                   f'<span class="ns-top"><span class="ns-game">{e(n["game"])}</span><time datetime="{e(n["when"])}:00+08:00">{when(n["when"])}</time></span>'
                   f'<b class="ns-head">{e(n["title"])}</b><span class="ns-sum" id="nss{k}">{e(n["summary"])}</span>'
                   + _art +
                   '</span></a>'
                   f'<button type="button" class="ns-drop" aria-expanded="false" aria-controls="nss{k}" aria-label="Show summary"></button>'
                   f'<a class="ns-go" href="{story_url(n)}">Read the full story ›</a></li>')
    _NSJS = "<script>(function(){const L=[...document.querySelectorAll('.nstrip .ns-tile')];if(!L.length)return;const set=(li,o)=>{li.classList.toggle('open',o);const b=li.querySelector('.ns-drop');b.setAttribute('aria-expanded',String(o));b.setAttribute('aria-label',o?'Hide summary':'Show summary')};const tog=li=>set(li,!li.classList.contains('open'));L.forEach((li,i)=>set(li,i===0));L.forEach(li=>{li.querySelector('.ns-drop').addEventListener('click',()=>tog(li));li.querySelector('.ns-link').addEventListener('click',e=>{e.preventDefault();tog(li)})})})();</script>"
    _nstrip = ('<!--news-strip--><section class="wrap nstrip" aria-labelledby="ns-h"><style>'
        '.nstrip{margin-top:clamp(28px,4vw,48px)}.nstrip .ns-tophead{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:0 0 18px}'
        '.nstrip h2{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:clamp(28px,3.4vw,40px);color:#fff;margin:0}'
        '.nstrip ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}'
        '.nstrip li a{display:flex;flex-direction:column;height:100%;border-radius:12px;overflow:hidden;text-decoration:none;color:#fff;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 10px 24px rgba(0,0,0,.3);transition:transform .2s,box-shadow .2s}'
        '.nstrip li a:hover{transform:translateY(-3px);box-shadow:inset 0 0 0 1px var(--c),0 16px 32px rgba(0,0,0,.42)}'
        '.nstrip .ns-pic{position:relative;display:block;height:170px;overflow:hidden;background:#121621 url(img/card-back-h.webp) center/cover no-repeat;border-bottom:2px solid var(--c)}'
        '.nstrip .ns-pic img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%}@media (max-width:560px){.nstrip .ns-pic img{object-position:50% 15%}}'
        '.nstrip .ns-pic img.prod{object-fit:contain;object-position:50% 50%;padding:12px;box-sizing:border-box;filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(-4px 0 12px rgba(0,229,255,.95)) drop-shadow(4px 0 12px rgba(255,0,200,.8));animation:prodGlow 3s linear infinite}'
        '.nstrip li:nth-child(2) .ns-pic img.prod{animation-delay:-1s}.nstrip li:nth-child(3) .ns-pic img.prod{animation-delay:-2s}'
        '@keyframes prodGlow{0%,100%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(-4px 0 12px rgba(0,229,255,.95)) drop-shadow(4px 0 12px rgba(255,0,200,.8))}33%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(0 -4px 12px rgba(255,0,200,.95)) drop-shadow(0 4px 12px rgba(255,200,40,.8))}66%{filter:drop-shadow(0 0 1.5px rgba(255,255,255,.95)) drop-shadow(0 0 4px rgba(255,255,255,.75)) drop-shadow(4px 0 12px rgba(255,200,40,.95)) drop-shadow(-4px 0 12px rgba(0,229,255,.8))}}'
        '@media (prefers-reduced-motion:reduce){.nstrip .ns-pic img.prod{animation:none}}'
        '.nstrip .ns-noimg{display:grid;place-items:center;height:100%;font-family:var(--f-display);font-size:22px;color:var(--c);text-transform:uppercase}'
        '.nstrip .ns-txt{display:flex;flex-direction:column;gap:6px;padding:12px 14px 16px}'
        '.nstrip .ns-top{display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap}'
        '.nstrip .ns-game{font-family:var(--f-mono,monospace);font-size:11px;letter-spacing:.06em;text-transform:uppercase;background:var(--c);color:#12162b;border-radius:999px;padding:2px 9px}'
        '.nstrip .ns-game{position:relative;overflow:hidden;isolation:isolate;box-shadow:0 0 10px color-mix(in srgb,var(--c) 70%,transparent);animation:nsTagGlow 2.4s ease-in-out infinite}'
        '.nstrip .ns-game::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(105deg,transparent 30%,rgba(255,255,255,.85) 50%,transparent 70%);background-size:250% 100%;animation:nsTagRun 2.4s linear infinite}'
        '.nstrip li:nth-child(2) .ns-game,.nstrip li:nth-child(2) .ns-game::after{animation-delay:-.8s}.nstrip li:nth-child(3) .ns-game,.nstrip li:nth-child(3) .ns-game::after{animation-delay:-1.6s}'
        '@keyframes nsTagRun{from{background-position:150% 0}to{background-position:-100% 0}}@keyframes nsTagGlow{0%,100%{box-shadow:0 0 6px color-mix(in srgb,var(--c) 55%,transparent)}50%{box-shadow:0 0 16px var(--c)}}'
        '@media (prefers-reduced-motion:reduce){.nstrip .ns-game,.nstrip .ns-game::after{animation:none}}'
        '.nstrip time{font-family:var(--f-mono,monospace);font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#8c93ad}'
        '.nstrip .ns-head{font-family:var(--f-display);font-weight:700;font-size:18px;line-height:1.2;color:var(--c)}'
        '.nstrip .ns-sum{display:block;color:#cfd4e6;font-size:14.5px;line-height:1.5;max-height:calc(1.5em * 4);overflow:hidden;-webkit-mask-image:linear-gradient(180deg,#000 calc(100% - 1.5em),transparent);mask-image:linear-gradient(180deg,#000 calc(100% - 1.5em),transparent)}'
        '.nstrip .ns-sum::first-letter{font-family:"DM Serif Display",Georgia,serif;font-weight:400;font-size:23px;line-height:.8;margin:0 1px 0 0;color:var(--c)}'
        '.nstrip .ns-all{font-family:var(--f-mono,monospace);font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#ffd23f;text-decoration:none}.nstrip .ns-all:hover{text-decoration:underline}'
        '.nstrip ul{align-items:start}.nstrip .ns-tile{position:relative;border-radius:12px;overflow:hidden;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 10px 24px rgba(0,0,0,.3)}'
        '.nstrip li a.ns-link{background:none;box-shadow:none;border-radius:0;padding-bottom:22px}.nstrip li a.ns-link:hover{transform:none;box-shadow:none}.nstrip .ns-tile:hover{box-shadow:inset 0 0 0 1px var(--c),0 16px 32px rgba(0,0,0,.42)}'
        '.nstrip .ns-tile:not(.open) .ns-sum{display:none}'
        '.nstrip .ns-art{display:none}'
        '.nstrip .ns-drop{position:absolute;right:4px;bottom:2px;z-index:3;width:30px;height:26px;padding:0;border:0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent}'
        '.nstrip .ns-drop::before{content:"";position:absolute;left:50%;top:50%;width:0;height:0;border-left:5.1px solid transparent;border-right:5.1px solid transparent;border-top:6.4px solid var(--c);transform:translate(-50%,-35%);filter:drop-shadow(0 0 3px var(--c)) drop-shadow(0 0 7px var(--c));animation:nsTri 2.2s ease-in-out infinite;transition:transform .25s}'
        '.nstrip .ns-tile.open .ns-drop{bottom:40px}.nstrip .ns-tile.open .ns-drop::before{transform:translate(-50%,-65%) rotate(180deg)}@keyframes nsTri{0%,100%{opacity:.75}50%{opacity:1}}'
        '.nstrip .ns-drop:focus-visible{outline:2px solid var(--c);outline-offset:-2px;border-radius:6px}'
        '.nstrip li a.ns-go{background:none;box-shadow:none;border-radius:0;height:auto;transition:none}.nstrip li a.ns-go:hover{transform:none;box-shadow:none}.nstrip .ns-go{display:none}.nstrip .ns-tile.open .ns-go{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:10px 12px 11px;border-top:1px solid color-mix(in srgb,var(--c) 45%,transparent);font-family:var(--f-mono,monospace);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--c);text-decoration:none;text-align:center}'
        '.nstrip .ns-tile.open .ns-go:hover{text-decoration:underline}.nstrip .ns-tile.open a.ns-link{padding-bottom:6px}'
        '@media (prefers-reduced-motion:reduce){.nstrip .ns-drop::before{animation:none;transition:none}}'
        '@media (max-width:560px){.nstrip ul{grid-template-columns:minmax(0,1fr);gap:8px}}.nstrip li a.ns-link{flex-direction:row}'
        '.nstrip .ns-pic{flex:0 0 92px;height:auto;min-height:110px;border-bottom:0;border-right:2px solid var(--c)}.nstrip .ns-pic img.prod{padding:6px}'
        '.nstrip .ns-txt{padding:8px 10px;gap:4px;justify-content:center;min-width:0}.nstrip .ns-head{font-family:var(--f-body);font-size:15px;line-height:1.25}'
        '.nstrip .ns-sum{font-size:13px;line-height:1.4;max-height:calc(1.4em * 3)}.nstrip .ns-sum::first-letter{font-size:19px}'
        '.nstrip .ns-tile:not(.open) .ns-sum{display:block}.nstrip .ns-tile .ns-go{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:10px 12px 11px;border-top:1px solid color-mix(in srgb,var(--c) 45%,transparent);font-family:var(--f-mono,monospace);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--c);text-decoration:none;text-align:center}.nstrip .ns-tile a.ns-link{padding-bottom:6px}.nstrip .ns-tile .ns-drop{bottom:40px}.nstrip .ns-tile.open .ns-sum{max-height:none;-webkit-mask-image:none;mask-image:none}.nstrip .ns-tile.open .ns-art{display:block;position:relative;color:#aeb4c8;font-size:13px;line-height:1.45;margin-top:4px;height:var(--rh,calc(1.45em * 5.6));overflow:hidden;-webkit-mask-image:linear-gradient(180deg,transparent,#000 1.1em,#000 calc(100% - 1.2em),transparent);mask-image:linear-gradient(180deg,transparent,#000 1.1em,#000 calc(100% - 1.2em),transparent)}.nstrip .ns-roll{display:block;animation:nsRoll var(--rd,20s) linear infinite}.nstrip .ns-roll>span{display:block;padding:.6em 0}@keyframes nsRoll{from{transform:translateY(0)}to{transform:translateY(-50%)}}@media (prefers-reduced-motion:reduce){.nstrip .ns-roll{animation:none}.nstrip .ns-roll>span+span{display:none}.nstrip .ns-tile.open .ns-art{height:auto;max-height:calc(1.45em * 8)}}'
        '.nstrip ul .ns-tile.open .ns-sum{max-height:calc(1.4em * 3);-webkit-mask-image:linear-gradient(180deg,#000 calc(100% - .7em),transparent);mask-image:linear-gradient(180deg,#000 calc(100% - .7em),transparent)}'  # open box: 3 lines, like the Guides boxes (user, Dec 7, 2026)
        '@media (min-width:561px){.nstrip ul .ns-tile:not(.open) .ns-sum{max-height:calc(1.4em * 4)}.nstrip ul .ns-tile.open .ns-art{height:calc(1.45em * 7.3)}.nstrip ul .ns-txt{padding:14px 16px 10px;gap:8px}.nstrip ul .ns-head{margin-bottom:2px}}'  # desktop +10% open and closed (user, Dec 7, 2026)
        '</style><div class="ns-tophead"><h2 id="ns-h">Latest Headlines</h2><a class="ns-all" href="news.html">All headlines →</a></div>'
        f'<ul>{"".join(_ns)}</ul>' + _NSJS + '</section><!--/news-strip-->')
    _t = _ix.read_text()
    _t2 = re.sub(r'<!--news-strip-->.*?<!--/news-strip-->', lambda m: _nstrip, _t, flags=re.S)
    if _t2 != _t:
        _ix.write_text(_t2); print('home: news strip updated')

# SEO pass (titles, share previews, structured data, sitemap.xml, robots.txt); safe to repeat
try:
    import subprocess
    subprocess.run([sys.executable, str(root/'tools'/'seo.py')], timeout=120)
except Exception as _e:
    print('seo skipped:', _e)
