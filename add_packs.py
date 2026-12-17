#!/usr/bin/env python3
"""Add a pack of designs to a shop folder, and record where it came from.

    python add_packs.py <shop folder> <pack folder> --name "Pack name" --license "CC0-1.0" [--url https://...]
                        [--category "Folder in designs/"]

Only add packs you have the right to use: your own drawings, or packs whose license allows copying and
sharing (for example CC0 or public domain). The license is shown in the gallery's About box.

- Pictures inside subfolders of the pack go to designs/<same subfolder>/; loose pictures go to --category.
- A picture already in the shop (same bytes) is skipped, so running it twice is safe.
- Transparent backgrounds become white, so line work reads on any screen.
- If the pack has a designs.csv (file,title,tags,style; title.en etc. for other languages), its rows are
  added to the shop's designs.csv with the new file names.
- The pack is recorded in sources.json; the build lists it under "Collections included".
"""
import argparse, csv, hashlib, io, json, shutil, sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit('Pillow is missing. Install it with:  python -m pip install Pillow')

IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.webp'}


def main():
    ap = argparse.ArgumentParser(description='Add a pack of designs to a shop folder.')
    ap.add_argument('shop'); ap.add_argument('pack')
    ap.add_argument('--name', required=True, help='name shown in the About box')
    ap.add_argument('--license', required=True, help='the license that lets you share these designs, e.g. CC0-1.0')
    ap.add_argument('--url', default='', help='where the pack came from')
    ap.add_argument('--category', default='', help='designs/ subfolder for pictures that are not in a subfolder')
    a = ap.parse_args()
    shop, pack = Path(a.shop), Path(a.pack)
    designs = shop / 'designs'
    designs.mkdir(parents=True, exist_ok=True)
    have = {hashlib.sha256(p.read_bytes()).hexdigest() for p in designs.rglob('*') if p.is_file() and p.suffix.lower() in IMAGE_EXT}
    pack_rows = {}
    if (pack / 'designs.csv').exists():
        with (pack / 'designs.csv').open(encoding='utf-8-sig', newline='') as f:
            pack_rows = {r['file']: r for r in csv.DictReader(f)}
    added, skipped, new_rows = [], 0, []
    for src in sorted(p for p in pack.rglob('*') if p.is_file() and p.suffix.lower() in IMAGE_EXT):
        rel = src.relative_to(pack).as_posix()
        folder = rel.rsplit('/', 1)[0] if '/' in rel else a.category
        if not folder:
            sys.exit(f'{rel} is not in a subfolder: give --category "Folder name"')
        data = src.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if sha in have:
            skipped += 1; continue
        im = Image.open(io.BytesIO(data))
        dest = designs / folder / src.name
        if im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info):
            rgba = im.convert('RGBA'); bg = Image.new('RGBA', rgba.size, 'white'); bg.alpha_composite(rgba)
            buf = io.BytesIO(); bg.convert('RGB').save(buf, 'PNG', optimize=True); data = buf.getvalue()
            dest = dest.with_suffix('.png')
        n = 2
        while dest.exists():
            dest = dest.with_name(f'{src.stem}-{n}{dest.suffix}'); n += 1
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        have.add(sha); have.add(hashlib.sha256(data).hexdigest())
        drel = dest.relative_to(designs).as_posix()
        added.append(drel)
        if rel in pack_rows:
            new_rows.append(dict(pack_rows[rel], file=drel))
    if new_rows:
        path = shop / 'designs.csv'
        old = []
        if path.exists():
            with path.open(encoding='utf-8-sig', newline='') as f:
                old = list(csv.DictReader(f))
        cols = list(dict.fromkeys([c for r in old + new_rows for c in r]))
        cols = ['file'] + [c for c in cols if c != 'file']
        with path.open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(old + new_rows)
    src_path = shop / 'sources.json'
    sources = json.loads(src_path.read_text(encoding='utf-8')) if src_path.exists() else []
    entry = next((s for s in sources if s.get('name') == a.name), None)
    if not entry:
        entry = dict(name=a.name, url=a.url, license=a.license, files=[]); sources.append(entry)
    entry.update(url=a.url or entry.get('url', ''), license=a.license)
    entry['files'] = sorted(set(entry.get('files', [])) | set(added))
    src_path.write_text(json.dumps(sources, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{len(added)} designs added, {skipped} already there. Recorded in {src_path}.')


if __name__ == '__main__':
    main()
