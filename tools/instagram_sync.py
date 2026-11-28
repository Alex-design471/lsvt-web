#!/usr/bin/env python3
"""Instagram-posztok behúzása a Hírek oldalra.

Mit csinál:
  1. lekéri a @ls_vt_powerteam legutóbbi posztjait (Instagram Graph API),
  2. letölti és lekicsinyíti a képeket (assets/news/<id>.webp),
  3. frissíti az assets/news.json-t,
  4. statikus HTML-t ír a hirek.html-be és a kezdőlap "Friss hírek" blokkjába
     (a <!--NEWS:START--> / <!--LATEST:START--> jelölők közé), hogy a Google is olvassa.

Környezeti változók (GitHub Actions secretként):
  IG_USER_ID       az Instagram üzleti/alkotói fiók azonosítója
  IG_ACCESS_TOKEN  Facebook-oldalhoz kötött, nem lejáró oldal-hozzáférési kulcs
  IG_TAG           (opcionális) csak az ezt a címkét tartalmazó posztok, pl. versenybeszamolo
  IG_LIMIT         (opcionális) hány poszt kerüljön ki, alapértelmezés 24

Használat:
  python3 tools/instagram_sync.py                  # API-ból frissít (ha nincs kulcs, csak újrarenderel)
  python3 tools/instagram_sync.py --render-only    # csak a meglévő news.json-ből renderel
  python3 tools/instagram_sync.py --seed posts.json --images DIR   # kezdő adatok betöltése fájlból
"""
import argparse, html, io, json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEWS_JSON = ROOT / 'assets/news.json'
IMG_DIR = ROOT / 'assets/news'
API = 'https://graph.facebook.com/v21.0'
HONAP = ['január', 'február', 'március', 'április', 'május', 'június', 'július', 'augusztus', 'szeptember', 'október', 'november', 'december']


def save_image(data: bytes, pid: str) -> str:
    from PIL import Image
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    im = Image.open(io.BytesIO(data)).convert('RGB')
    im.thumbnail((1200, 1200))
    out = IMG_DIR / f'{pid}.webp'
    im.save(out, 'WEBP', quality=80)
    return f'assets/news/{pid}.webp'


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'lsvt-news-sync'}), timeout=60) as r:
        return r.read()


def from_api(user_id: str, token: str, limit: int, tag: str):
    q = urllib.parse.urlencode({'fields': 'id,caption,media_type,media_url,thumbnail_url,permalink,timestamp',
                                'limit': 50, 'access_token': token})
    items = json.loads(fetch(f'{API}/{user_id}/media?{q}'))['data']
    posts = []
    for it in items:
        cap = it.get('caption') or ''
        if tag and f'#{tag.lower()}' not in cap.lower():
            continue
        src_url = it.get('thumbnail_url') if it.get('media_type') == 'VIDEO' else it.get('media_url')
        img = None
        if src_url:
            existing = IMG_DIR / f"{it['id']}.webp"
            img = f"assets/news/{it['id']}.webp" if existing.exists() else save_image(fetch(src_url), it['id'])
        posts.append({'id': it['id'], 'timestamp': it['timestamp'], 'caption': cap, 'permalink': it['permalink'],
                      'image': img, 'video': it.get('media_type') == 'VIDEO'})
        if len(posts) >= limit:
            break
    return posts


def from_seed(path: str, images: str):
    posts = []
    for it in json.load(open(path)):
        img = save_image(open(Path(images) / it['src'], 'rb').read(), it['id']) if it.get('src') else None
        posts.append({'id': it['id'], 'timestamp': it['timestamp'], 'caption': it.get('caption', ''),
                      'permalink': it['permalink'], 'image': img, 'video': False})
    return posts


def hu_date(ts: str) -> str:
    d = datetime.strptime(ts[:10], '%Y-%m-%d')
    return f'{d.year}. {HONAP[d.month - 1]} {d.day}.'


def split_caption(cap: str):
    """Az első sor/mondat lesz a cím, a többi a szöveg. Hashtag-sorokat a címből kihagyjuk."""
    cap = cap.strip()
    if not cap:
        return 'Pillanat a pályáról', ''
    first, _, rest = cap.partition('\n')
    m = re.match(r'(.{12,90}?[.!?])\s', first + ' ')
    if len(first) > 90 and m:
        title, rest = m.group(1), first[m.end() - 1:].strip() + ('\n' + rest if rest else '')
    else:
        title = first if len(first) <= 90 else first[:87].rsplit(' ', 1)[0] + '…'
        if len(first) > 90:
            rest = first + ('\n' + rest if rest else '')
    return title.strip(), rest.strip()


def para(text: str) -> str:
    out = []
    for block in re.split(r'\n\s*\n', text):
        b = html.escape(block.strip()).replace('\n', '<br>')
        b = re.sub(r'(https?://[^\s<]+)', r'<a href="\1" target="_blank" rel="noopener nofollow">\1</a>', b)
        if b:
            out.append(f'<p>{b}</p>')
    return ''.join(out)


def article(p, big=True):
    title, body = split_caption(p['caption'])
    img = (f'<img src="{p["image"]}" alt="{html.escape(title)}" loading="lazy" width="1200" height="1200">' if p.get('image') else '')
    date = f'<time datetime="{p["timestamp"][:10]}">{hu_date(p["timestamp"])}</time>'
    if not big:
        return (f'<a class="news-card" href="hirek.html#p-{p["id"]}">{img}<div>{date}<h3>{html.escape(title)}</h3></div></a>')
    return (f'<article class="news-item" id="p-{p["id"]}"><div class="news-media">{img}</div><div class="news-text">{date}'
            f'<h2>{html.escape(title)}</h2>{para(body)}'
            f'<a class="hero-shop" href="{p["permalink"]}" target="_blank" rel="noopener">Megnézem Instagramon ↗</a></div></article>')


def replace_block(path: Path, marker: str, content: str):
    s = path.read_text()
    pat = re.compile(rf'(<!--{marker}:START-->).*?(<!--{marker}:END-->)', re.S)
    if not pat.search(s):
        sys.exit(f'Hiányzó jelölő: {marker} a {path.name} fájlban')
    path.write_text(pat.sub(lambda m: m.group(1) + content + m.group(2), s))


def render(posts):
    posts = sorted(posts, key=lambda p: p['timestamp'], reverse=True)
    items = ''.join(article(p) for p in posts) or '<p class="steps">Hamarosan jönnek az első beszámolók.</p>'
    replace_block(ROOT / 'hirek.html', 'NEWS', items)
    latest = ''.join(article(p, big=False) for p in posts[:3])
    replace_block(ROOT / 'index.html', 'LATEST', latest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--render-only', action='store_true')
    ap.add_argument('--seed'); ap.add_argument('--images')
    a = ap.parse_args()
    if a.seed:
        posts = from_seed(a.seed, a.images)
    elif a.render_only or not (os.environ.get('IG_USER_ID') and os.environ.get('IG_ACCESS_TOKEN')):
        if not a.render_only:
            print('Nincs IG_USER_ID / IG_ACCESS_TOKEN: csak újrarenderelés a meglévő adatokból.')
        posts = json.loads(NEWS_JSON.read_text()) if NEWS_JSON.exists() else []
    else:
        posts = from_api(os.environ['IG_USER_ID'], os.environ['IG_ACCESS_TOKEN'],
                         int(os.environ.get('IG_LIMIT', '24')), os.environ.get('IG_TAG', '').lstrip('#'))
        keep = {p['id'] for p in posts}
        for f in IMG_DIR.glob('*.webp'):
            if f.stem not in keep:
                f.unlink()
    NEWS_JSON.write_text(json.dumps(posts, ensure_ascii=False, indent=1) + '\n')
    render(posts)
    print(f'{len(posts)} poszt kész.')


if __name__ == '__main__':
    main()
