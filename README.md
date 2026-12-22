# Dirt Town Skills

Skills that teach AI assistants (Claude, and others that read `SKILL.md` folders) how to make **Dirt Town** maps, missions and Workshop mods. Download one, add it to your assistant, and ask it to build or fix things with you.

Unofficial and community-made. Not affiliated with the developers of Dirt Town.

## Skills

| Skill | What it knows | Version |
|---|---|---|
| [dirt-town-mapmaking](skills/dirt-town-mapmaking/) | Site format, recipe tools, natural-looking terrain, water, roads, all 24 mission task kinds, all 76 recipe tools seen in real maps, Workshop mods (format 2, Luau scripts, measured field ranges, trailers, conveyors), checkers for mods and maps, a critique tool, stock materials and prices | 1.5.1 |

## Download

Get the ready-to-install `.zip` from **[Releases](https://github.com/beaugabou48-ux/dirt-town-skills/releases)**, then follow [INSTALL.md](skills/dirt-town-mapmaking/INSTALL.md).

## Check a mod or a map before starting the game

The game reads mods at startup and again when you press reload at the main menu, and it stops at a mod's first error. [`check_mod.py`](skills/dirt-town-mapmaking/scripts/check_mod.py) lists all the errors it can find at once, using ranges measured in the game:

```
python check_mod.py "%APPDATA%\Dirt Town\<steam id>\mods\my_mod"
python check_mod.py --all "%APPDATA%\Dirt Town\<steam id>\mods"
```

A map loads even when the game drops some of its rows, so a mission can vanish without a word on screen. [`check_site.py`](skills/dirt-town-mapmaking/scripts/check_site.py) lists the rows the game would drop. It also names the fields the game ignores without a word, and machines that would end up missing:

```
python check_site.py "%APPDATA%\Dirt Town\<steam id>\sites\My Map"
```

[`critique.py`](skills/dirt-town-mapmaking/scripts/critique.py) starts an honest critique of a mod or a map: what it can measure, what looks wrong, and the questions only your eyes can answer.

```
python critique.py <mod or map folder> --phase 1 --append PHASES.md
```

They need Python 3.11 or newer and nothing else.

How far to trust them:

- **Mods:** we broke 200 copies of our own mods at random and wrote down the checker's answers before starting the game. It caught 146 of the 158 mods the game refused (92%), and raised no false alarm on the 42 that loaded. We then added the 12 it missed. The rules added in v1.5.1 (ids, sounds, size limits, one engine) come from the game's own messages and the developers' guide: the game has not judged those yet.
- **Maps:** it names exactly the rows the game dropped in 14 map loads. Those loads were also used to write its rules, so it has not had a blind test yet.
- **Figures in the pages:** materials, prices, roads, lists and field ranges are compared with the game's own data by a script of ours: 992 facts, all in agreement on 22 Dec 2026. Rules of behaviour can't be checked that way, and that is where our mistakes were. Each page marks how we know what it says.
- A clean report is not a promise. The game's log stays the final word.

## Thanks

- [jbeck1563](https://github.com/jbeck1563): ten careful reports and two pull requests, behind most of v1.5.1.

## Share your own skill

New skills and fixes are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md), then open a pull request.

## Ground rules

- Never include the game's own files, or tools that unpack or modify them.
- Only share work you made, or work you have permission to share.
- Mark what you tested in game and what you didn't.

## License

[MIT](LICENSE): anyone can use, change and share these skills. By sending a pull request you agree your contribution is shared under the same license.
