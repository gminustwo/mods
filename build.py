#!/usr/bin/env python3
"""Checks every mod and makes the site: python build.py [OUT] (_site). With an error nothing is made.

GAME/ID/mod.json is a mod, with its .zip and pictures beside it (README.md says what goes in). For each game there is
GAME/catalog.json, which the program's "Get mods" page reads:
{"format": 1, "mods": [{"id", "name", "author", "kind", "version", "date", "about", "url", "size", "sha256", "thumb", "page"}]}
The three addresses in it are relative to the catalog's own. thumb is a .png of 256 x 144 with 8 bits a channel and opacity: the program
reads no others."""
import hashlib
import html
import io
import json
import os
import re
import shutil
import struct
import sys
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = 'https://github.com/gminustwo/mods'
GAMES = {'replumbed': {'name': 'Replumbed', 'about': 'the PC port of New Super Mario Bros. for the Nintendo DS',
                       'url': 'https://github.com/gminustwo/replumbed'}}
KINDS = {'character': ('Character', 'Characters'), 'level': ('Levels', 'Levels and games'), 'textures': ('Texture pack', 'Texture packs')}
NEEDS = {'name': 40, 'author': 40, 'version': 12, 'date': 10, 'about': 70}       # the most letters of each
LARGEST = 95 << 20                                      # bytes: GitHub takes no file of 100 MB or more
MOST_INSIDE = 1 << 30                                   # bytes, unpacked
WIDE = 1280, 720
THUMB = 256, 144

# What may be in a mod's .zip, by what a file starts with; what else is known there says why it can't be.
PATCHES = {'.xdelta': b'\xd6\xc3\xc4', '.vcdiff': b'\xd6\xc3\xc4', '.bps': b'BPS1', '.ups': b'UPS1', '.ips': b'PATCH', '.ppf': b'PPF',
           '.nmp': b'\x15NSMBe'}
TAKES = {'character': {'.nsmbcharacter': b'NSMBMODL'}, 'level': PATCHES, 'textures': {'.nsmbhd': b'NSMBHD01'}}
WORDS = '.txt', '.md'                                   # may come with any of them
LOGO = bytes.fromhex('24ffae51699aa221')                # every DS game has it at 0xC0


class Wrong(Exception):
    pass


def check_zip(data, kind):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        entries = [e for e in z.infolist() if not e.is_dir()]
        if sum(e.file_size for e in entries) > MOST_INSIDE:
            raise Wrong('it is too large unpacked')
        if z.testzip():
            raise Wrong('its .zip is damaged')
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, struct.error) as e:
        raise Wrong(f'its .zip can\'t be read: {e}') from None
    good = 0
    for e in entries:
        ending = os.path.splitext(e.filename)[1].lower()
        with z.open(e) as f:
            start = f.read(0x1200)
        if e.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise Wrong(f'{e.filename} is packed in a way that the program can\'t unpack')
        if ending == '.nds' or start[0xC0:0xC8] == LOGO:
            raise Wrong(f'{e.filename} is a whole game: only a patch of it can be here')
        if start[2:9] == b'Mario2d' or start[0x1002:0x1009] == b'Mario2d':
            raise Wrong(f'{e.filename} is a save file')
        if ending in WORDS:
            if b'\0' in start:
                raise Wrong(f'{e.filename} is not text')
        elif ending in TAKES[kind]:
            if not start.startswith(TAKES[kind][ending]):
                raise Wrong(f'{e.filename} is not what its name says, or a pack that is made from a game\'s own files')
            good += 1
        else:
            raise Wrong(f'{e.filename} doesn\'t belong in a mod of the kind "{kind}"')
    if not good:
        raise Wrong('there is nothing for the game in its .zip')


def read(game, mod):
    folder = os.path.join(HERE, game, mod)
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', mod) or len(mod) > 40:
        raise Wrong('its folder\'s name may only have small letters, digits and single hyphens')
    try:
        with open(os.path.join(folder, 'mod.json'), encoding='utf-8') as f:
            m = json.load(f)
    except (OSError, ValueError) as e:
        raise Wrong(f'mod.json: {e}') from None
    for key, most in NEEDS.items():
        v = m.get(key)
        if not isinstance(v, str) or not v.strip() or len(v) > most or re.search(r'[\0-\x1f\x7f]', v):
            raise Wrong(f'"{key}" has to be there, with at most {most} letters')
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', m['date']):
        raise Wrong('"date" has to be like 2026-12-31')
    if m.get('kind') not in KINDS:
        raise Wrong(f'"kind" has to be one of {", ".join(KINDS)}')
    if not isinstance(m.get('description'), list) or not all(isinstance(p, str) for p in m['description']):
        raise Wrong('"description" has to be a list of paragraphs')
    if not isinstance(m.get('ai', ''), str) or not isinstance(m.get('credits', ''), str):
        raise Wrong('"ai" and "credits" have to be text')
    pictures = m.get('pictures')
    if not isinstance(pictures, list) or not 1 <= len(pictures) <= 6:
        raise Wrong('it needs 1 to 6 pictures')
    for name in [m.get('file'), *pictures]:
        if not isinstance(name, str) or not re.fullmatch(r'[\w][\w .()-]*', name) or not os.path.isfile(os.path.join(folder, name)):
            raise Wrong(f'{name} is not in its folder')
    if not m['file'].lower().endswith('.zip'):
        raise Wrong('"file" has to be a .zip')
    with open(os.path.join(folder, m['file']), 'rb') as f:
        m['data'] = f.read(LARGEST + 1)
    if len(m['data']) > LARGEST:
        raise Wrong(f'its .zip is larger than {LARGEST >> 20} MB')
    check_zip(m['data'], m['kind'])
    m['images'] = []
    for name in pictures:
        try:
            with Image.open(os.path.join(folder, name)) as i:
                m['images'].append(i.convert('RGB'))    # (saved again below: nothing of what else the file has gets out)
        except (OSError, ValueError, Image.DecompressionBombError) as e:
            raise Wrong(f'{name}: {e}') from None
    m['id'], m['game'] = mod, game
    return m


def fitted(image, size):
    """All of a picture of about that shape, else its middle."""
    w, h = image.size
    k = max(size[0] / w, size[1] / h)
    image = image.resize((max(size[0], round(w * k)), max(size[1], round(h * k))), Image.LANCZOS)
    x, y = (image.width - size[0]) // 2, (image.height - size[1]) // 2
    return image.crop((x, y, x + size[0], y + size[1]))


def megabytes(n):
    return f'{n / 1048576:.1f} MB' if n >= 104858 else f'{max(1, round(n / 1024))} KB'


# ---------------------------------------------------------------- the pages

def page(title, about, up, body, script=False):
    e = html.escape
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'self'; font-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'">
<title>{e(title)}</title>
<meta name="description" content="{e(about)}">
<link rel="icon" href="{up}icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}style.css">
</head>
<body>
<header class="bar">
<a class="brand" href="{up or './'}"><img src="{up}icon.svg" alt="" width="30" height="30">Replumbed <span>Mods</span></a>
<nav><a href="{REPO}/issues/new?template=submit-mod.yml">Submit a mod</a><a href="{GAMES['replumbed']['url']}">Get Replumbed</a></nav>
</header>
<main>
{body}
</main>
<footer>
<p>Mods belong to the people who made them. This site has no games and none of their files: Replumbed needs your own copy of New Super Mario Bros. Not affiliated with Nintendo.</p>
<p><a href="{REPO}/issues/new?template=problem.yml">Report a mod</a><a href="{REPO}">Source</a><a href="{up}replumbed/catalog.json">Catalog</a></p>
</footer>
{f'<script src="{up}site.js"></script>' if script else ''}
</body>
</html>
'''


def front(mods):
    e = html.escape
    kinds = [k for k in KINDS if any(m['kind'] == k for m in mods)]
    chips = ''.join(f'<button type="button" data-kind="{k}" aria-pressed="false">{KINDS[k][1]}</button>' for k in kinds)
    filters = f'''<div class="filters" hidden>
<input type="search" placeholder="Search" aria-label="Search mods">
<div class="chips"><button type="button" data-kind="" aria-pressed="true">All</button>{chips}</div>
</div>''' if len(mods) > 1 else ''
    cards = '\n'.join(f'''<li data-kind="{m['kind']}" data-words="{e((m['name'] + ' ' + m['author'] + ' ' + m['about']).lower())}">
<a href="{m['game']}/{m['id']}/">
<img src="{m['game']}/{m['id']}/1.jpg" alt="" width="{WIDE[0]}" height="{WIDE[1]}" loading="lazy">
<div><p class="kind">{KINDS[m['kind']][0]}</p><h2>{e(m['name'])}</h2><p>{e(m['about'])}</p><p class="small">{e(m['author'])} &middot; {megabytes(len(m['data']))}</p></div>
</a></li>''' for m in mods)
    return page('Replumbed Mods', 'Characters, levels and texture packs for Replumbed, the PC port of New Super Mario Bros.', '', f'''<section class="intro">
<h1>Mods for Replumbed</h1>
<p>Characters, levels and texture packs. In the game, open <b>Mods</b>, then <b>Get mods</b>: each one downloads, installs and comes off again with one button.</p>
</section>
{filters}
<ul class="cards">
{cards}
</ul>
<p class="none" hidden>No mod matches.</p>''', script=len(mods) > 1)


def own_page(m):
    e, one, name = html.escape, KINDS[m['kind']][0], html.escape(m['name'])
    where = {'character': 'Characters', 'level': 'Levels and games', 'textures': 'Texture packs'}[m['kind']]
    pictures = ''.join(f'<img src="{i}.jpg" alt="{name}, picture {i}" width="{WIDE[0]}" height="{WIDE[1]}">' for i in range(1, len(m['images']) + 1))
    text = ''.join(f'<p>{e(p)}</p>' for p in m['description'])
    more = ''.join(f'<div><dt>{k}</dt><dd>{e(v)}</dd></div>' for k, v in
                   [('Version', m['version']), ('Updated', m['date']), ('Size', megabytes(len(m['data']))), ('Credits', m.get('credits', '')), ('Use of AI', m.get('ai', ''))] if v)
    return page(f'{m["name"]} - Replumbed Mods', m['about'], '../../', f'''<p class="up"><a href="../../">All mods</a></p>
<article>
<div class="pictures">{pictures}</div>
<div class="side">
<p class="kind">{one}</p>
<h1>{name}</h1>
<p class="by">by {e(m['author'])}</p>
{text}
<a class="get" href="{e(m['file'].replace(' ', '%20'))}" download>Download</a>
<h2>Install</h2>
<p>In Replumbed 0.0.8 or newer: <b>Mods</b>, <b>Get mods</b>, <b>Download</b>. Or download it here and drop the .zip on Replumbed's start screen.</p>
<h2>Uninstall</h2>
<p>Press <b>Remove</b> on the same page, or the cross beside it on the <b>Mods</b> page under {where}. Your saves stay.</p>
<dl>{more}<div><dt>SHA-256</dt><dd class="sum">{m['sha256']}</dd></div></dl>
</div>
</article>''')


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, '_site')
    mods, wrong = [], 0
    for game in GAMES:
        for mod in sorted(os.listdir(os.path.join(HERE, game))):
            if not os.path.isdir(os.path.join(HERE, game, mod)):
                continue
            try:
                mods.append(read(game, mod))
            except Wrong as e:
                print(f'error: {game}/{mod}: {e}', file=sys.stderr)
                wrong += 1
    if wrong:
        sys.exit(1)
    mods.sort(key=lambda m: m['name'].lower())
    mods.sort(key=lambda m: m['date'], reverse=True)
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, 'site.js')) and os.listdir(out):
            sys.exit(f'error: {out} has something else in it')
        shutil.rmtree(out)
    shutil.copytree(os.path.join(HERE, 'site'), out)
    for m in mods:
        to = os.path.join(out, m['game'], m['id'])
        os.makedirs(to)
        m['sha256'] = hashlib.sha256(m['data']).hexdigest()
        with open(os.path.join(to, m['file']), 'wb') as f:
            f.write(m['data'])
        for i, image in enumerate(m['images'], 1):
            fitted(image, WIDE).save(os.path.join(to, f'{i}.jpg'), quality=88, optimize=True)
        fitted(m['images'][0], THUMB).convert('RGBA').save(os.path.join(to, 'thumb.png'), optimize=True)
        with open(os.path.join(to, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(own_page(m))
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(front(mods))
    for game in GAMES:
        listed = [{**{k: m[k] for k in ('id', 'name', 'author', 'kind', 'version', 'date', 'about')}, 'url': f'{m["id"]}/{m["file"].replace(" ", "%20")}',
                   'size': len(m['data']), 'sha256': m['sha256'], 'thumb': f'{m["id"]}/thumb.png', 'page': f'{m["id"]}/'} for m in mods if m['game'] == game]
        os.makedirs(os.path.join(out, game), exist_ok=True)
        with open(os.path.join(out, game, 'catalog.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'format': 1, 'mods': listed}, f, ensure_ascii=False, indent=1)
    print(f'{len(mods)} mod{"s" if len(mods) != 1 else ""} in {out}')


if __name__ == '__main__':
    main()
