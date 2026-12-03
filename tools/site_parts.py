"""Shared page parts copied from index.html into every other page:
the holo nav bar (under the top binder) and the Newsletter box + its script (above the bottom binder)."""
import re

def _cut(src, start, end_marker):
    a = src.index(start); b = src.index(end_marker, a) + len(end_marker)
    return src[a:b]

def navbar(src, current):
    """The nav bar from index.html with aria-current on `current` (e.g. 'news.html')."""
    nav = _cut(src, '<div class="wrap navbar-wrap">', '</nav>\n</div>')
    nav = nav.replace(' aria-current="page"', '')
    return nav.replace(f'href="{current}"', f'href="{current}" aria-current="page"', 1)

def newsletter_section(src):
    """The Newsletter section from index.html (goes right before the footer so it joins the bottom binder)."""
    return _cut(src, '<section class="wrap signup-deck"', '</section>')

def newsletter_script(src):
    """The script that handles the Newsletter form (goes after the footer)."""
    return '<script>\n' + _cut(src, '  /* sign-up boxes:', '.finally(()=>{btn.disabled=false})})})})();') + '\n</script>'


# ---- one page per story / clip (shared by build_news, build_archive, seo) ----
import unicodedata as _ud
def story_url(n):
    """news-YYYY-MM-DD-<slug>.html (the Home headline box builds the same name in JS)"""
    t = _ud.normalize('NFKD', n['title']).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70].rstrip('-')
    return f"news-{n['when'][:10]}-{t}.html"

def story_items(news, posts):
    """Every story that gets its own page: each news.json entry, plus each posted clip that has
    no news entry (older clips), so every clip is discoverable on its own URL.
    Returns [(item, post_or_None)] newest first."""
    pw = {p.get('when'): p for p in posts}
    nw = {n.get('when') for n in news}
    out = [(n, pw.get(n.get('when'))) for n in news]
    for p in posts:
        if p.get('when') not in nw and p.get('title') and p.get('clip') and not p.get('story_when'):
            out.append(({'title': p['title'], 'summary': p.get('blurb') or p['title'], 'game': p.get('game', ''),
                         'when': p['when'], 'source': p.get('source', '')}, p))
    out.sort(key=lambda x: x[0].get('when', ''), reverse=True)
    return out

def clip_page(p, news):
    """URL of the page that carries this clip (a duplicate clip points at its story via story_when)."""
    w = p.get('story_when') or p.get('when')
    for n in news:
        if n.get('when') == w:
            return story_url(n)
    return story_url(p)

# glass dropdown filter styles shared by Market and Library (copied from build_news.py .game-pick)
PICK_CSS = r"""/* game dropdowns, same look as the Headlines page (Dec 3, 2026) */
.game-pick{display:flex;align-items:center;gap:12px;flex-basis:100%;width:100%;box-sizing:border-box;padding:4px 6px 4px 18px;border-radius:12px;background:linear-gradient(135deg,rgba(255,255,255,.14),rgba(255,255,255,.04));border:1px solid rgba(255,255,255,.22);box-shadow:inset 0 1px 0 rgba(255,255,255,.25),0 8px 24px rgba(0,0,0,.28);-webkit-backdrop-filter:blur(12px) saturate(140%);backdrop-filter:blur(12px) saturate(140%)}
.game-pick:focus-within{border-color:rgba(233,196,106,.75)}
.game-pick>span{flex:none;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:#aeb6d3}
.game-pick select{flex:1;min-width:0;appearance:none;-webkit-appearance:none;font-family:var(--f-mono);font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#fff;background:transparent url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%23e9c46a' stroke-width='2'/%3E%3C/svg%3E") no-repeat right 14px center;border:0;border-radius:8px;padding:12px 40px 12px 4px;cursor:pointer}
.game-pick select:focus-visible{outline:none}
.game-pick select option{background:#16224d;color:#fff;text-transform:none}
.pick-row{display:flex;gap:12px;flex-basis:100%;width:100%}
.pick-row>.game-pick{flex:1 1 0;min-width:0}
@media (max-width:560px){.pick-row{flex-direction:column;gap:10px}}"""
