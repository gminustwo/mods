# Mods

[![Discord](https://img.shields.io/discord/1576040809227227343?label=Discord&logo=discord&logoColor=white&color=5865F2)](https://discord.gg/Rhee3R4sZH)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/rengar)

Mods for the gminustwo ports: **[gminustwo.github.io/mods](https://gminustwo.github.io/mods/)**

| Game | Its mods | In the game |
|---|---|---|
| [Replumbed](https://github.com/gminustwo/replumbed), the PC port of New Super Mario Bros. for the Nintendo DS | [characters, levels, texture packs](https://gminustwo.github.io/mods/replumbed/) | 0.0.8 or newer: "Mods" in the menu |
| [Reprimed](https://github.com/gminustwo/reprimed), the PC port of Metroid Prime Remastered for the Nintendo Switch | [controls, ways to play, looks, textures](https://gminustwo.github.io/mods/reprimed/) | 1.0.0 or newer: "Mods" in the menu |
| [Red Two](https://github.com/gminustwo/red_two), the PC port of Star Wars: Rogue Squadron II - Rogue Leader for the GameCube | [looks, ways to play, texture packs](https://gminustwo.github.io/mods/red_two/) | 1.7.1 or newer: "Mods" in the menu |
| [Twin Snakes Decomp](https://github.com/gminustwo/mgs-snakes), the PC port of Metal Gear Solid: The Twin Snakes for the GameCube | [characters, looks, ways to play, controls, texture packs](https://gminustwo.github.io/mods/mgs-snakes/) | 2.0.1 or newer: "Mods" in the menu |

A mod is downloaded, installed and removed inside the game. For Replumbed, a download from the site can also be dropped on its start screen.

## Adding a mod

[Submit it with the form](https://github.com/gminustwo/mods/issues/new?template=submit-mod.yml), or open a pull request with a folder
`GAME/NAME/` (`replumbed/my-mod/`):

- `mod.json`: see [Bolt's](replumbed/bolt/mod.json). `about` is the line in the list, at most 70 letters; `credits` and `ai` (what was made with
  AI) can be left out.
- The mod as a `.zip` of at most 95 MB. For Replumbed, by `kind`: `character` is a finished `.nsmbcharacter`, `level` one or more patches
  (`.xdelta`, `.bps`, `.ups`, `.ips`, `.ppf`, `.nmp`), `textures` a `.nsmbhd`. For Reprimed, `controls`, `gameplay` and `look` are a
  `mod.ini` like [Flick Stick's](reprimed/flick-stick), which switches on something that the program can do: a mod there has no code of its
  own. An idea for one that the program can't do yet goes to its
  [Feature Requests](https://github.com/gminustwo/reprimed/discussions/categories/feature-requests). `textures` (and `look`, if it has some) is
  a `mod.ini` without `feature` like [OG Door Texture's](reprimed/og-door-texture) and a folder `textures` with replacement textures, `.png` or
  `.dds`, under the names that "Dump textures" on the game's Mods page gives them. For Red Two, `look`, `gameplay` and
  `textures` are a `mod.ini` like [Heavy Lasers'](red_two/heavy-lasers) with either or both of these: `codes.ini`, with Gecko codes, Action
  Replay codes or patches as in Dolphin for the USA disc (`codes_GSWP64.ini` and so on for the others), and a folder `textures` with
  replacement textures under Dolphin's names. Twin Snakes Decomp's `look`, `gameplay`, `controls` and `textures` are the same (`codes.ini` for
  the USA discs, `codes_GGSPA4.ini` and `codes_GGSJA4.ini` for Europe and Japan), and its `mod.ini` can also hold a look for the whole picture, in
  a few numbers: see [Noir's](mgs-snakes/noir). Its `character` is a model with a skeleton (`.glb` or `.vrm`) and a `mod.ini`:
  [Making a character](mgs-snakes/MAKING-A-CHARACTER.md) says how. A `.txt` or `.md` may be beside them.
- 1 to 6 pictures of the mod itself, 1280 x 720 or larger. The first one is in the list.

For an update, replace the `.zip` and change `version` and `date`: the game then offers it to those who have the mod.

`python build.py` (needs Pillow) checks everything and makes the site in `_site`; the same runs for every pull request. What gets merged into
`main` is on the site a minute later.

## Adding a game

A game is an entry in `GAMES` in `build.py` (its name, its kinds of mods and what their files start with), a folder with its `icon.svg` and its mods, and a line in the
issue forms and in the table above. Its page is `gminustwo.github.io/mods/GAME/`, and the game reads `gminustwo.github.io/mods/GAME/catalog.json`.

## Rules

- Only what you made yourself, or may share. Say whose work is in it.
- Textures may be based on a game's own, as long as you made them: repainted or redrawn, not the game's files as they are.
- No ROMs, no save files, and no models, music or sounds taken from a game. The packs that Replumbed makes from your copies of the
  newer games, and characters made from a game's disc, stay on your own PC.
- Every mod is looked at before it goes up, and can be taken down.

## Reporting a problem

[Report a mod](https://github.com/gminustwo/mods/issues/new?template=problem.yml) that doesn't work or has something in it that isn't its
author's. If it doesn't work, add the log from the session where it happened: each start writes a new file in `user/logs` next to the program (on
Android and macOS, in the app's data folder), so take the one with the right time in its name. Bugs in a game itself go to
its own issues: [Replumbed](https://github.com/gminustwo/replumbed/issues), [Reprimed](https://github.com/gminustwo/reprimed/issues),
[Red Two](https://github.com/gminustwo/red_two/issues), [Twin Snakes Decomp](https://github.com/gminustwo/mgs-snakes/issues).

## License

The site's own code is under the [GPL-3.0](LICENSE), its font, Inter, under the [OFL](site/fonts/OFL.txt). Each mod belongs to who made it.
