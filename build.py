#!/usr/bin/env python3
"""Build an offline tattoo gallery: one HTML file with every design inside.

    python build.py <shop folder> [--lang es|en] [--lite] [--out file.html]

The shop folder holds shop.json, a designs/ folder (one subfolder per category) and,
optionally, designs.csv, categories.csv and sources.json. See README.md.
"""
import argparse, base64, collections, csv, hashlib, html, io, json, re, sys, unicodedata
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit('Pillow is missing. Install it with:  python -m pip install Pillow')

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'template'
IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tif', '.tiff'}
WEB_MIME = {'JPEG': 'image/jpeg', 'PNG': 'image/png', 'WEBP': 'image/webp', 'GIF': 'image/gif'}
ICONS = {'equipment', 'ink', 'price', 'offline', 'star', 'heart', 'search', 'download', 'expand'}
STYLE_WORDS = {'unisex': 'unisex', 'u': 'unisex', 'femenino': 'femenino', 'feminine': 'femenino', 'f': 'femenino',
               'masculino': 'masculino', 'masculine': 'masculino', 'm': 'masculino'}


def die(msg):
    sys.exit('error: ' + msg)


def slug(s):
    s = unicodedata.normalize('NFD', str(s)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'x'


def pick(row, key, lang):
    """A value for the language: key.<lang> wins over key. Works for dicts from JSON or CSV rows."""
    if not row:
        return None
    v = row.get(f'{key}.{lang}')
    if v in (None, ''):
        v = row.get(key)
    if isinstance(v, dict):
        v = v.get(lang) or next(iter(v.values()), None)
    return v


def nice_title(stem):
    s = re.sub(r'^[\d\s._-]+', '', stem) or stem
    s = re.sub(r'[_-]+', ' ', s).strip()
    return s[:1].upper() + s[1:]


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig', newline='') as f:
        return [{(k or '').strip(): (v or '').strip() for k, v in r.items()} for r in csv.DictReader(f)]


def split_list(s):
    return [x.strip() for x in re.split(r'[;,]', s or '') if x.strip()]


# ---------- images ----------
def prepare_image(path, max_side, lite):
    """Return (mime, bytes, thumb_bytes_or_None). Full mode keeps the original file when the browser can show it."""
    data = path.read_bytes()
    im = Image.open(io.BytesIO(data))
    fmt = im.format
    alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
    rotated = False
    try:
        rotated = im.getexif().get(0x0112, 1) not in (1, None)
    except Exception:
        pass
    work = None

    def loaded():
        nonlocal work
        if work is None:
            work = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            if alpha:   # transparent background -> white, so designs read on any screen
                rgba = work.convert('RGBA'); bg = Image.new('RGBA', rgba.size, 'white'); bg.alpha_composite(rgba); work = bg
            work = work.convert('RGB')
        return work

    if lite:
        im2 = loaded().copy(); im2.thumbnail((800, 800), Image.Resampling.LANCZOS)
        buf = io.BytesIO(); im2.save(buf, 'WEBP', quality=62, method=6)
        mime, out, size = 'image/webp', buf.getvalue(), im2.size
    elif fmt in ('JPEG', 'PNG', 'WEBP') and not alpha and not rotated and max(im.size) <= max_side:
        mime, out, size = WEB_MIME[fmt], data, im.size   # untouched: same bytes as the original file
    else:
        im2 = loaded().copy()
        if max(im2.size) > max_side:
            im2.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        if alpha or fmt == 'PNG':
            im2.save(buf, 'PNG', optimize=True); mime = 'image/png'
        else:
            im2.save(buf, 'JPEG', quality=92, optimize=True); mime = 'image/jpeg'
        out, size = buf.getvalue(), im2.size
    thumb = None
    if max(size) > 640:   # a small picture for the grid; the viewer shows the full file
        im3 = loaded().copy(); im3.thumbnail((420, 420), Image.Resampling.LANCZOS)
        buf = io.BytesIO(); im3.save(buf, 'WEBP', quality=82, method=6); thumb = buf.getvalue()
    return mime, out, thumb


# ---------- the catalogue ----------
def scan(shop_dir, lang, loc):
    designs = shop_dir / 'designs'
    if not designs.is_dir():
        die(f'{designs} does not exist. Put your designs in it, one folder per category.')
    rows = {r.get('file', '').replace('\\', '/'): r for r in read_csv(shop_dir / 'designs.csv') if r.get('file')}
    cat_rows = {r.get('folder', ''): r for r in read_csv(shop_dir / 'categories.csv') if r.get('folder')}
    ids_path = shop_dir / 'ids.json'
    ids = json.loads(ids_path.read_text(encoding='utf-8')) if ids_path.exists() else {}
    files = sorted(p for p in designs.rglob('*') if p.is_file() and p.suffix.lower() in IMAGE_EXT and not p.name.startswith('.'))
    skipped = sorted(p for p in designs.rglob('*') if p.is_file() and not p.name.startswith('.') and p.suffix.lower() not in IMAGE_EXT)
    for p in skipped:
        print(f'  skipped (not a picture this build reads): {p.relative_to(shop_dir)}')
    if not files:
        die('no pictures found in designs/. JPG, PNG and WebP work best.')
    by_sha = collections.OrderedDict()
    for p in files:
        rel = p.relative_to(designs).as_posix()
        folder = rel.split('/')[0] if '/' in rel else ''
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        r = rows.get(rel) or rows.get('designs/' + rel) or {}
        cr = cat_rows.get(folder, {})
        cat_label = pick(cr, 'label', lang) or (re.sub(r'^\d+[\s._-]*', '', folder) if folder else loc['other_category'])
        cat_id = slug(re.sub(r'^\d+[\s._-]*', '', folder) or folder) if folder else 'other'
        if sha in by_sha:   # the same picture in two folders: one design in both categories
            it = by_sha[sha]
            if cat_id not in it['categories']:
                it['categories'].append(cat_id)
            continue
        style = [STYLE_WORDS[w.lower()] for w in re.split(r'[\s;,]+', pick(r, 'style', lang) or '') if w.lower() in STYLE_WORDS]
        by_sha[sha] = dict(path=p, rel=rel, sha=sha, folder=folder, cat_label=cat_label,
                           title=pick(r, 'title', lang) or nice_title(p.stem), category=cat_id, categories=[cat_id],
                           orientation=sorted(set(style), key=['unisex', 'femenino', 'masculino'].index) or ['unisex'],
                           tags=[t.lower() for t in split_list(pick(r, 'tags', lang))][:8])
    # stable numbers: a design keeps its number when files are added, moved or renamed
    nxt = max([int(v) for v in ids.values()] + [0]) + 1
    for it in by_sha.values():
        if it['sha'] not in ids:
            ids[it['sha']] = nxt; nxt += 1
        it['id'] = int(ids[it['sha']])
    ids_path.write_text(json.dumps(ids, indent=1) + '\n', encoding='utf-8')
    items = sorted(by_sha.values(), key=lambda x: x['id'])
    cats, seen = [], set()
    for folder in sorted({it['folder'] for it in items}):
        it0 = next(i for i in items if i['folder'] == folder)
        if it0['category'] not in seen:
            seen.add(it0['category']); cats.append((it0['category'], it0['cat_label']))
    return items, cats


def build(args):
    shop_dir = Path(args.shop).resolve()
    if not (shop_dir / 'shop.json').exists():
        die(f'{shop_dir / "shop.json"} is missing. Copy example-shop/shop.json and edit it.')
    shop = json.loads((shop_dir / 'shop.json').read_text(encoding='utf-8'))
    lang = args.lang or shop.get('language', 'es')
    loc_path = TEMPLATE / 'locales' / f'{lang}.json'
    if not loc_path.exists():
        die(f'no translation for "{lang}". Available: ' + ', '.join(p.stem for p in (TEMPLATE / 'locales').glob('*.json')))
    loc = json.loads(loc_path.read_text(encoding='utf-8'))
    S = lambda k, d='': (pick(shop, k, lang) if pick(shop, k, lang) is not None else d)
    name = S('name') or die('shop.json needs a "name".')

    items, cats = scan(shop_dir, lang, loc)
    print(f'{len(items)} designs in {len(cats)} categories')

    # featured order: the shop's picks, then one from each category in turn
    by_rel = {it['rel']: it for it in items}
    picks = [by_rel[f].get('id') for f in (shop.get('featured') or []) if f in by_rel]
    hero = [by_rel[f]['id'] for f in (shop.get('hero') or []) if f in by_rel]
    order, used = list(dict.fromkeys(hero + picks)), set(hero + picks)
    queues = [[it['id'] for it in items if it['category'] == c and it['id'] not in used] for c, _ in cats]
    while any(queues):
        for q in queues:
            if q:
                order.append(q.pop(0))
    hero = (hero + [i for i in order if i not in hero])[:3]

    # pictures: grid thumbnails first, in the order the grid shows them, then the large files
    max_side = int(shop.get('maxImageSide', 2400))
    store = {}
    for n, it in enumerate(items, 1):
        store[it['id']] = prepare_image(it['path'], max_side, args.lite)
        if n % 100 == 0:
            print(f'  {n} pictures ready')
    for k, it in enumerate(items):
        it['k'] = k
    by_id = {it['id']: it for it in items}
    b64 = lambda b: base64.b64encode(b).decode()
    el = []
    for i in order:
        k = by_id[i]['k']; mime, data, th = store[i]
        el.append((f'th-{k}', f'<script type="text/plain" id="th-{k}">{b64(th)}</script>') if th else
                  (f'img-{k}', f'<script type="text/plain" id="img-{k}" data-m="{mime}">{b64(data)}</script>'))
    for i in order:
        k = by_id[i]['k']; mime, data, th = store[i]
        if th:
            el.append((f'img-{k}', f'<script type="text/plain" id="img-{k}" data-m="{mime}">{b64(data)}</script>'))
    count = collections.Counter(c for it in items for c in it['categories'])
    payload = dict(items=[dict(id=it['id'], k=it['k'], title=it['title'], category=it['category'], categories=it['categories'],
                               orientation=it['orientation'], tags=it['tags']) for it in items],
                   categories=[dict(id=c, label=l, count=count[c]) for c, l in cats if count[c]],
                   heroIds=hero, featuredIds=order, seq=[e[0] for e in el], sz=[-(-len(e[1]) // 1024) for e in el])
    metadata = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')

    # sources: packs added with add_packs.py
    sources = json.loads((shop_dir / 'sources.json').read_text(encoding='utf-8')) if (shop_dir / 'sources.json').exists() else []
    sha_of = {it['rel']: it['sha'] for it in items}
    lis = []
    for s in sources:
        n = len({sha_of[f] for f in s.get('files', []) if f in sha_of})
        if not n:
            continue
        line = (loc['source_line_one'] if n == 1 else loc['source_line']).format(n=fmt_num(n, loc), license=html.escape(pick(s, 'license', lang) or '?'))
        nm = html.escape(pick(s, 'name', lang) or '?')
        url = s.get('url', '')
        a = f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">{nm}</a>' if url.startswith(('https://', 'http://')) else nm
        lis.append(f'<li>{a}: {line}</li>')
    sources_block = (f'<p class="small-note"><strong>{esc(loc["sources_title"])}</strong> {esc(loc["sources_links"])}</p>'
                     f'<ul class="small-note sources">{"".join(lis)}</ul>') if lis else ''

    colors = dict(ink='#162e3b', accent='#28536a', paper='#f4f5f2', alert='#963e52')
    colors.update({k: v for k, v in (shop.get('colors') or {}).items() if re.fullmatch(r'#[0-9a-fA-F]{6}', str(v))})
    r_, g_, b_ = (int(colors['ink'][i:i + 2], 16) for i in (1, 3, 5))
    colors['ink_bar'] = f'rgba({r_},{g_},{b_},.93)'
    initial = (S('initial') or name.strip()[:1] or '?')[:2]
    fav = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='"
           + colors['ink'].replace('#', '%23') + "'/%3E%3Ctext x='32' y='45' text-anchor='middle' font-family='Arial' font-size='39' "
           "font-weight='bold' fill='white'%3E" + html.escape(initial).replace("'", '%27') + '%3C/text%3E%3C/svg%3E')

    benefits = [b for b in (shop.get('benefits') or []) if pick(b, 'title', lang)][:3]
    benefits_html = ('<section class="benefits" aria-label="' + esc(loc['benefits_aria']) + '"><div class="wrap benefits-inner">' +
                     ''.join(f'<div class="benefit"><svg><use href="#i-{b.get("icon") if b.get("icon") in ICONS else "star"}"/></svg><div>'
                             f'<strong>{esc(pick(b, "title", lang))}</strong><p>{esc(pick(b, "text", lang) or "")}</p></div></div>' for b in benefits)
                     + '</div></section>') if benefits else ''
    note = S('footerNote')
    footer_note = (f'<span class="footer-love">{esc(note)} <span aria-hidden="true" style="color:#c4566b">♥</span></span>' if note else '')
    about_note = f'<p class="small-note"><strong>{esc(note)}.</strong></p>' if note else ''
    has_style = any(set(it['orientation']) - {'unisex'} for it in items)
    storage = slug(S('storageKey') or name)
    file_prefix = re.sub(r'[^A-Za-z0-9-]+', '-', S('filePrefix') or slug(name).upper()).strip('-') or 'GALLERY'
    id_prefix = S('idPrefix', '#')
    font_dir = TEMPLATE / 'fonts'

    special = {
        'lang': html.escape(lang), 'favicon': fav, 'total': fmt_num(len(items), loc), 'storage': storage, 'fileprefix': file_prefix,
        'idprefix_norm': re.escape(norm(id_prefix)) if norm(id_prefix) else 'x^', 'orient_hidden': '' if has_style else ' style="display:none"',
        'benefits': benefits_html, 'footer_note': footer_note, 'about_note': about_note,
        'about_categories': f'<p>{esc(S("aboutCategories") or loc["about_categories"])}</p>',
        'disclaimer': (esc(loc['disclaimer_a']) + esc(name) + esc(loc['disclaimer_b'])) if shop.get('inspirationDisclaimer', True) else '',
        'quality_note': esc(loc['quality_lite' if args.lite else 'quality_full']),
        'sources_block': sources_block,
        'font': b64((font_dir / 'BarlowCondensed-ExtraBold.ttf').read_bytes()),
        'font_license': (font_dir / 'OFL.txt').read_text(encoding='utf-8').replace('</', '<\\/'),
        'metadata': metadata, 'image_store': '\n'.join(e[1] for e in el),
    }
    shop_defaults = {'searchHint': loc.get('search_hint_default', ''), 'viewerText': loc.get('viewer_text_default', ''),
                     'kicker': '', 'heroTitle': name, 'heroText': '', 'studioTitle': '', 'studioText': '',
                     'tagline': '', 'caption': '', 'description': '', 'idPrefix': id_prefix}

    def shopval(k):
        v = S(k, None)
        return shop_defaults.get(k, '') if v in (None, '') else v

    def sub(m):
        key = m.group(1)
        if key in special:
            return special[key]
        kind, _, k = key.rpartition(':')
        val = shopval(k[5:]) if k.startswith('shop.') else (colors[k[6:]] if k.startswith('color.') else loc.get(k))
        if val is None:
            die(f'template text "{k}" is missing from locales/{lang}.json')
        if kind == 'js':
            return js_str(val)
        if kind == 'css':
            return str(val).replace('\\', '\\\\').replace('"', '\\"')
        if kind == 'tpl':
            return esc(val).replace('`', '&#96;').replace('${', '$&#123;')
        return esc(val).replace('\n', '<br>') if k.startswith('shop.') else esc(val)

    tpl = (TEMPLATE / 'gallery.html').read_text(encoding='utf-8')
    out_html = re.sub(r'\{\{([a-zA-Z0-9_.:]+)\}\}', sub, tpl)
    out = Path(args.out) if args.out else shop_dir / (file_prefix + ('-lite' if args.lite else '') + ('' if lang == shop.get('language', 'es') else '-' + lang) + '.html')
    out.write_text(out_html, encoding='utf-8')
    print(f'wrote {out} ({out.stat().st_size / 1e6:.1f} MB, {sum(1 for v in store.values() if v[2])} thumbnails)')


def esc(s):
    return html.escape(str(s), quote=True)


def norm(s):
    s = unicodedata.normalize('NFD', str(s))
    s = re.sub(r'[\u0300-\u036f]', '', s).lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def js_str(s):
    s = str(s).replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n').replace('\r', '').replace('<', '\\x3c')
    return "'" + s + "'"


def fmt_num(n, loc):
    return f'{n:,}'.replace(',', loc.get('thousands', ','))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Build an offline tattoo gallery from a shop folder.')
    ap.add_argument('shop', help='the shop folder (with shop.json and designs/)')
    ap.add_argument('--lang', help='es or en; defaults to "language" in shop.json')
    ap.add_argument('--lite', action='store_true', help='smaller file for phones with little memory (pictures at 800 px)')
    ap.add_argument('--out', help='output file (default: <shop folder>/<NAME>.html)')
    build(ap.parse_args())
