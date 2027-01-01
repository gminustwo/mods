#!/usr/bin/env python3
"""Checks every mod and makes the site: python build.py [OUT] (_site). With an error nothing is made.

GAME/ID/mod.json is a mod, with its .zip and pictures beside it (README.md says what goes in). The front page has the games. Each game has its
own page, GAME/, with its mods, and GAME/catalog.json, which the program's own page with mods reads:
{"format": 1, "mods": [{"id", "name", "author", "kind", "version", "date", "about", "url", "size", "sha256", "thumb", "thumb_sha256", "page"}]}
The three addresses in it are relative to the catalog's own. thumb is a .png of 640 x 360 with 8 bits a channel and opacity: the program
reads no others. thumb_sha256 changes with it: a program that keeps the pictures sees that it needs the new one."""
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
NEEDS = {'name': 40, 'author': 40, 'version': 12, 'date': 10, 'about': 70}       # the most letters of each
LARGEST = 95 << 20                                      # bytes: GitHub takes no file of 100 MB or more
MOST_INSIDE = 1 << 30                                   # bytes, unpacked
WIDE = 1280, 720
THUMB = 640, 360

# What a patch starts with.
PATCHES = {'.xdelta': b'\xd6\xc3\xc4', '.vcdiff': b'\xd6\xc3\xc4', '.bps': b'BPS1', '.ups': b'UPS1', '.ips': b'PATCH', '.ppf': b'PPF',
           '.nmp': b'\x15NSMBe'}
# What the GameCube ports' mods are made of: Gecko / Action Replay codes and replacement textures with Dolphin's names, and a mod.ini about them.
GAMECUBE = {'.ini': (b'[mod]', b'[Gecko]', b'[ActionReplay]', b'[OnFrame]'), '.png': b'\x89PNG\r\n\x1a\n', '.dds': b'DDS '}
# A character's model for the GameCube ports: a .glb file (a .vrm is one too), looked through by check_model.
MODEL = {'.ini': (b'[mod]',), '.glb': b'glTF\2\0\0\0', '.vrm': b'glTF\2\0\0\0'}
# What Reprimed's are made of: a mod.ini, and textures named as its "Dump textures" names them.
REPRIMED = {'.ini': b'[mod]', '.png': b'\x89PNG\r\n\x1a\n', '.dds': b'DDS '}
# The games. kinds: what one is called, what several are, and what may be in its .zip, by what such a file starts with. (check_zip says why
# other files that it knows can't be: a new game may have more of those.) needs: a file that has to be in every one.
# textures: what the whole name of a texture in it has to be like.
GAMES = {
    'replumbed': {
        'name': 'Replumbed', 'about': 'the PC port of New Super Mario Bros. for the Nintendo DS', 'url': 'https://github.com/gminustwo/replumbed',
        'kinds': {'character': ('Character', 'Characters', {'.nsmbcharacter': b'NSMBMODL'}), 'level': ('Levels', 'Levels and games', PATCHES),
                  'textures': ('Texture pack', 'Texture packs', {'.nsmbhd': b'NSMBHD01'})},
        'line': 'Characters, levels and texture packs',
        'how': 'In the game, open the menu and go to <b>Mods</b>: each one downloads, installs and comes off again with one button.',
        'install': 'In Replumbed 0.0.8 or newer: open the menu in the game, go to <b>Mods</b> and press <b>Download</b>. Or download it here and drop '
                   'the .zip on Replumbed\'s start screen.',
        'remove': 'Press the cross on its card on the same page. Your saves stay.',
        'legal': 'Replumbed needs your own copy of New Super Mario Bros. Not affiliated with Nintendo.'},
    'reprimed': {
        'name': 'Reprimed', 'about': 'the PC port of Metroid Prime Remastered for the Nintendo Switch', 'url': 'https://github.com/gminustwo/reprimed',
        'kinds': {'controls': ('Controls', 'Controls', {'.ini': b'[mod]'}), 'gameplay': ('Gameplay', 'Gameplay', {'.ini': b'[mod]'}),
                  'look': ('Look', 'Looks', REPRIMED), 'textures': ('Textures', 'Textures', REPRIMED)},
        'needs': 'mod.ini', 'textures': r'textures/(.+/)?tex_\d+x\d+_[0-9a-f]{16}\.(png|dds)',
        'line': 'Control schemes, other ways to play, other looks and textures',
        'how': 'In the game, open the menu and go to <b>Mods</b>: each one downloads, installs and comes off again there. They need '
               'Reprimed 1.0.0 or newer; those with textures, 1.0.1 or newer.',
        'install': 'In Reprimed 1.0.0 or newer (1.0.1 for a mod with textures): open the menu (F1, or Back and Start together), go to <b>Mods</b> and press <b>Download</b>. Or download it here '
                   'and unpack the .zip into a folder with the mod\'s name in the game\'s <b>mods</b> folder (<b>NAME</b>).',
        'remove': 'Select it on the same page and press X (Delete on a keyboard); twice for a mod with textures.',
        'legal': 'Reprimed needs your own copy of Metroid Prime Remastered. Not affiliated with Nintendo.'},
    'red_two': {
        'name': 'Red Two', 'about': 'the PC port of Star Wars: Rogue Squadron II - Rogue Leader for the GameCube',
        'url': 'https://github.com/gminustwo/red_two',
        'kinds': {'look': ('Look', 'Looks', GAMECUBE), 'gameplay': ('Gameplay', 'Gameplay', GAMECUBE), 'textures': ('Texture pack', 'Texture packs', GAMECUBE)},
        'needs': 'mod.ini',
        'line': 'Other looks, other ways to play and texture packs',
        'how': 'In the game, open the menu and go to <b>Mods</b>: each one downloads, installs, goes on and off and comes off again there. They need '
               'Red Two 1.7.1 or newer.',
        'install': 'In Red Two 1.7.1 or newer: open the menu (F1, or Back and Start together), go to <b>Mods</b> and press <b>Download</b>. Or download it here '
                   'and unpack the .zip into a folder with the mod\'s name in the game\'s <b>mods</b> folder (<b>NAME</b>); it is there at the next start.',
        'remove': 'Select it on the same page and press X (Delete on a keyboard) twice. To leave it out for now, switch it off.',
        'legal': 'Red Two needs your own copy of Rogue Leader. Not affiliated with Lucasfilm, Disney, Factor 5 or Nintendo.'},
    'mgs-snakes': {
        'name': 'Twin Snakes Decomp', 'about': 'the PC port of Metal Gear Solid: The Twin Snakes for the GameCube',
        'url': 'https://github.com/gminustwo/mgs-snakes',
        'kinds': {'character': ('Character', 'Characters', MODEL), 'look': ('Look', 'Looks', GAMECUBE), 'gameplay': ('Gameplay', 'Gameplay', GAMECUBE),
                  'controls': ('Controls', 'Controls', GAMECUBE), 'textures': ('Texture pack', 'Texture packs', GAMECUBE)},
        'needs': 'mod.ini',
        'line': 'Characters, looks, other ways to play, controls and texture packs',
        'how': 'In the game, open the menu and go to <b>Mods</b>: each one downloads, installs, goes on and off and comes off again there. They need '
               'Twin Snakes Decomp 2.0.1 or newer. Any model with a skeleton can be a character: '
               '<a href="https://github.com/gminustwo/mods/blob/main/mgs-snakes/MAKING-A-CHARACTER.md">how to make one</a>.',
        'install': 'In Twin Snakes Decomp 2.0.1 or newer: open the menu (F1, or Back and Start together), go to <b>Mods</b> and press <b>Get</b>. Or download '
                   'it here and unpack the .zip into a folder with the mod\'s name in the game\'s <b>mods</b> folder (<b>NAME</b>).',
        'remove': 'Select it on the same page and press X (Delete on a keyboard) twice. To leave it out for now, switch it off.',
        'legal': 'Twin Snakes Decomp needs your own copy of The Twin Snakes. Not affiliated with Konami or Nintendo.'}}
WORDS = '.txt', '.md'                                   # may come with any of them
LOGO = bytes.fromhex('24ffae51699aa221')                # every DS game has it at 0xC0


class Wrong(Exception):
    pass


def check_model(name, data):
    """A .glb or .vrm that the program can read: everything inside the one file, a body with a skeleton"""
    try:
        long, kind = struct.unpack_from('<II', data, 12)
        m = json.loads(data[20:20 + long].decode('utf-8'))
        if kind != 0x4E4F534A or not isinstance(m, dict):
            raise ValueError
    except (struct.error, ValueError):
        raise Wrong(f'{name} is damaged') from None
    if not m.get('skins') or not any('skin' in n for n in m.get('nodes', [])):
        raise Wrong(f'{name} has no skeleton, so nothing in it could move')
    if any('uri' in x for x in m.get('buffers', []) + m.get('images', [])):
        raise Wrong(f'{name} needs other files: export it as one .glb with everything in it')
    for packed in ('KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_texture_basisu', 'EXT_texture_webp'):
        if packed in m.get('extensionsRequired', []):
            raise Wrong(f'{name} is compressed in a way that the program can\'t read ({packed}): export it without')


def check_zip(data, game, kind):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        entries = [e for e in z.infolist() if not e.is_dir()]
        if sum(e.file_size for e in entries) > MOST_INSIDE:
            raise Wrong('it is too large unpacked')
        if z.testzip():
            raise Wrong('its .zip is damaged')
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, struct.error) as e:
        raise Wrong(f'its .zip can\'t be read: {e}') from None
    good, textures, takes, like = 0, 0, GAMES[game]['kinds'][kind][2], GAMES[game].get('textures')
    for e in entries:
        ending = os.path.splitext(e.filename)[1].lower()
        with z.open(e) as f:
            start = f.read(0x1200)
            if ending in ('.glb', '.vrm') and ending in takes and start.startswith(takes[ending]):
                check_model(e.filename, start + f.read())
        if e.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise Wrong(f'{e.filename} is packed in a way that the program can\'t unpack')
        if ending == '.nds' or start[0xC0:0xC8] == LOGO:
            raise Wrong(f'{e.filename} is a whole game: only a patch of it can be here')
        if start[2:9] == b'Mario2d' or start[0x1002:0x1009] == b'Mario2d':
            raise Wrong(f'{e.filename} is a save file')
        if ending in WORDS:
            if b'\0' in start:
                raise Wrong(f'{e.filename} is not text')
        elif ending in takes:
            if not start.startswith(takes[ending]):
                raise Wrong(f'{e.filename} is not what its name says, or a pack that is made from a game\'s own files')
            if like and ending in ('.png', '.dds'):
                if not re.fullmatch(like, e.filename):
                    raise Wrong(f'{e.filename}: a texture has to be in the folder "textures", with the name that the program gives it')
                textures += 1
            good += 1
        else:
            raise Wrong(f'{e.filename} doesn\'t belong in a mod of the kind "{kind}"')
    if not good:
        raise Wrong('there is nothing for the game in its .zip')
    if like and kind == 'textures' and not textures:
        raise Wrong('there are no textures in its .zip')
    needs = GAMES[game].get('needs')
    if needs and needs not in [e.filename for e in entries]:
        raise Wrong(f'there is no {needs} in its .zip (not in a folder there)')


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
    if m.get('kind') not in GAMES[game]['kinds']:
        raise Wrong(f'"kind" has to be one of {", ".join(GAMES[game]["kinds"])}')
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
    check_zip(m['data'], game, m['kind'])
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

def page(title, about, up, body, game=None, script=False):
    """up: the way to the front page. game: whose page it is (None: the front page)."""
    e, g = html.escape, GAMES.get(game)
    icon = f'{up}{game}/icon.svg' if g else 'icon.svg'
    links = f'<a href="{up}">All games</a><a href="{REPO}/issues/new?template=submit-mod.yml">Submit a mod</a><a href="{g["url"]}">Get {e(g["name"])}</a>' \
        if g else f'<a href="{REPO}/issues/new?template=submit-mod.yml">Submit a mod</a>'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'self'; font-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'">
<title>{e(title)}</title>
<meta name="description" content="{e(about)}">
<link rel="icon" href="{icon}" type="image/svg+xml">
<link rel="stylesheet" href="{up}style.css">
</head>
<body>
<header class="bar">
<a class="brand" href="{f'{up}{game}/' if g else './'}"><img src="{icon}" alt="" width="30" height="30">{e(g['name']) if g else 'gminustwo'} <span>Mods</span></a>
<nav>{links}</nav>
</header>
<main>
{body}
</main>
<footer>
<p>Mods belong to the people who made them. This site has no games{f': {e(g["legal"])}' if g else '. Not affiliated with the companies that made them.'}</p>
<p><a href="{REPO}/issues/new?template=problem.yml">Report a mod</a><a href="{REPO}">Source</a>{f'<a href="{up}{game}/catalog.json">Catalog</a>' if g else ''}</p>
</footer>
{f'<script src="{up}site.js"></script>' if script else ''}
</body>
</html>
'''


def front(mods):
    """The games, each with the picture of its newest mod."""
    e, cards = html.escape, []
    for game, g in GAMES.items():
        own = [m for m in mods if m['game'] == game]
        picture = f'<img src="{game}/{own[0]["id"]}/1.jpg" alt="" width="{WIDE[0]}" height="{WIDE[1]}">' if own else ''
        cards.append(f'''<li><a href="{game}/">{picture}
<div><h2>{e(g['name'])}</h2><p>{e(g['about'][0].upper() + g['about'][1:])}</p><p class="small">{len(own)} mod{'s' if len(own) != 1 else ''}</p></div>
</a></li>''')
    return page('gminustwo Mods', 'Mods for the gminustwo ports', '', f'''<section class="intro">
<h1>Mods</h1>
<p>For the gminustwo ports. Pick a game to see its mods.</p>
</section>
<ul class="cards">
{chr(10).join(cards)}
</ul>''')


def game_page(game, mods):
    e, g, kinds = html.escape, GAMES[game], GAMES[game]['kinds']
    used = [k for k in kinds if any(m['kind'] == k for m in mods)]
    chips = ''.join(f'<button type="button" data-kind="{k}" aria-pressed="false">{kinds[k][1]}</button>' for k in used)
    filters = f'''<div class="filters" hidden>
<input type="search" placeholder="Search" aria-label="Search mods">
<div class="chips"><button type="button" data-kind="" aria-pressed="true">All</button>{chips}</div>
</div>''' if len(mods) > 1 else ''
    cards = '\n'.join(f'''<li data-kind="{m['kind']}" data-words="{e((m['name'] + ' ' + m['author'] + ' ' + m['about']).lower())}">
<a href="{m['id']}/">
<img src="{m['id']}/1.jpg" alt="" width="{WIDE[0]}" height="{WIDE[1]}" loading="lazy">
<div><p class="kind">{kinds[m['kind']][0]}</p><h2>{e(m['name'])}</h2><p>{e(m['about'])}</p><p class="small">{e(m['author'])} &middot; {megabytes(len(m['data']))}</p></div>
</a></li>''' for m in mods)
    return page(f'{g["name"]} Mods', f'{g["line"]} for {g["name"]}, {g["about"]}', '../', f'''<section class="intro">
<h1>Mods for {e(g['name'])}</h1>
<p>{e(g['line'])}. {g['how']}</p>
</section>
{filters}
<ul class="cards">
{cards}
</ul>
<p class="none" hidden>No mod matches.</p>''', game, script=len(mods) > 1)


def own_page(m):
    g = GAMES[m['game']]
    e, one, name = html.escape, g['kinds'][m['kind']][0], html.escape(m['name'])
    pictures = ''.join(f'<img src="{i}.jpg" alt="{name}, picture {i}" width="{WIDE[0]}" height="{WIDE[1]}">' for i in range(1, len(m['images']) + 1))
    text = ''.join(f'<p>{e(p)}</p>' for p in m['description'])
    more = ''.join(f'<div><dt>{k}</dt><dd>{e(v)}</dd></div>' for k, v in
                   [('Version', m['version']), ('Updated', m['date']), ('Size', megabytes(len(m['data']))), ('Credits', m.get('credits', '')), ('Use of AI', m.get('ai', ''))] if v)
    return page(f'{m["name"]} - {g["name"]} Mods', m['about'], '../../', f'''<p class="up"><a href="../">All mods for {e(g['name'])}</a></p>
<article>
<div class="pictures">{pictures}</div>
<div class="side">
<p class="kind">{one}</p>
<h1>{name}</h1>
<p class="by">by {e(m['author'])}</p>
{text}
<a class="get" href="{e(m['file'].replace(' ', '%20'))}" download>Download</a>
<h2>Install</h2>
<p>{g['install'].replace('NAME', m['id'])}</p>
<h2>Uninstall</h2>
<p>{g['remove']}</p>
<dl>{more}<div><dt>SHA-256</dt><dd class="sum">{m['sha256']}</dd></div></dl>
</div>
</article>''', m['game'])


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
        with open(os.path.join(to, 'thumb.png'), 'rb') as f:
            m['thumb_sha256'] = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(to, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(own_page(m))
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(front(mods))
    for game in GAMES:
        listed = [{**{k: m[k] for k in ('id', 'name', 'author', 'kind', 'version', 'date', 'about')}, 'url': f'{m["id"]}/{m["file"].replace(" ", "%20")}',
                   'size': len(m['data']), 'sha256': m['sha256'], 'thumb': f'{m["id"]}/thumb.png', 'thumb_sha256': m['thumb_sha256'],
                   'page': f'{m["id"]}/'} for m in mods if m['game'] == game]
        os.makedirs(os.path.join(out, game), exist_ok=True)
        shutil.copy(os.path.join(HERE, game, 'icon.svg'), os.path.join(out, game))
        with open(os.path.join(out, game, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(game_page(game, [m for m in mods if m['game'] == game]))
        with open(os.path.join(out, game, 'catalog.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'format': 1, 'mods': listed}, f, ensure_ascii=False, indent=1)
    print(f'{len(mods)} mod{"s" if len(mods) != 1 else ""} in {out}')


if __name__ == '__main__':
    main()
