# Stock game data and exe diagnostics

Values seen in the game's own files. Never edit, repack or redistribute stock files: quote values, don't ship copies. The game's archive is protected, and this skill doesn't explain how to open it.

## Build seen

- `Dirt Town 0.2.0 (8bc760ee0dcf)`, December 2026: first on Steam's staging3 branch, now the **public** build (Steam build 27535554). Values can change with any update, so recheck them against the game's log and behaviour.
- The version text doesn't pin the files: two builds with the same version string can differ.

## What the game ships

`machines/` (98 files: item TOML, `*.walk.toml` for driver animation, `*_rig.toml`, meshes) · `materials/materials.toml` · `sites/valley`, `sites/flower_hill` (recipe, `versions/`, imprints, `.water`) · `roads.toml` · `world.toml` · `shop.toml` · `ship.toml` · `trees.toml` · `vegetation.toml` · `rock.toml` · `props.toml` · `lashing.toml` · `loadout.toml` · `race.toml` · `paints.toml` · `audio.toml` · `lang/*.toml` (24 locales) · `brushes/`, `avatar/`, `sounds/`, `ui/`.

## Materials (S, `materials/materials.toml`)

There are 17 materials. Repose angle °, bulk density kg/m³, sale price per unit:

| name | repose | density | price | notes |
|---|---|---|---|---|
| sand | 34 | 1600 | 30 | no cohesion, loose bearing |
| gravel | 38 | 1800 | 40 | prized |
| clay | 50 | 1600 | 10 | cohesion 1.2, undrained, wet shear 0.3 |
| dirt | 50 | 1600 | 10 | like clay, clumps |
| topsoil / duff | 45 | 1300 | 10 | litter; duff is damper |
| moraine | 38 | 1800 | 10 | |
| rock | 89 | 2700 | 50 | hard, fertile |
| quartz | 89 | 3400 | 550 | hard; its fines become quartz_gravel |
| quartz_gravel | 38 | 3000 | 550 | prized |
| rusty_ore ("ironstone") | 42 | 3000 | 200 | prized |
| rusty_ore_2 | 42 | 3000 | 200 | default = false |
| blue_ore_2 ("azurite") | 42 | 3000 | 600 | default = false |
| asphalt / concrete | 60 | 2400 | 10 | hard; concrete span 8 |
| ice | 60 | 917 | — | shear 0.16 |
| snow | 38 | 200 | — | overlay, packs |

Aliases accepted in rows:
- `roadmix`, `rubble`, `timber` and `blackjack` → gravel;
- `tilled` → topsoil; `walk` → concrete; `chert` → moraine; `paint_rock` → dirt;
- `space_rock` → quartz; `space_gravel` → quartz_gravel;
- `blue_ore` → rusty_ore; `blue_ore_3` → rusty_ore_2.

Azurite is `blue_ore_2`. `blue_ore` is ironstone.

## Roads (S, `roads.toml`)

Profiles a road can take: residential, street, alley, main, avenue, divided, boulevard, lane, one_way, one_way_two_lane, country, single_track.

Layer stacks: paved is gravel 0.30 + asphalt 0.10 with a 0.5 m shoulder; dirt is gravel 0.25; rail is gravel 0.40; path is gravel 0.10; paved_path is gravel 0.10 + asphalt 0.05.

Other values:
- Grade: max 8 %, main 6 %.
- Bridge: concrete, deck 0.6, clear 2.5, headroom 4.5, piers every 12 m.
- Ditch: width 4.8, depth 0.6–1.2, fall 0.5 %, vegetation `ditch` with a `heath` bank.
- Road culvert: bore 0.4, cover 0.25.
- Buyable creek pipes: `pipe` costs 2000 and `pipe_small` costs 1000. They are placed in game on a tow chain and carry water under fill.

## World and economy (S, `world.toml`, `shop.toml`, `ship.toml`)

- The game autosaves every 5 min and keeps 5 backups. Water texel is 2 m with 4 substeps.
- Respawn costs 100, free within 50 m. Delivery costs 200, flat up to 8, capped at 1000. Crew pay multipliers are 1, 1.5, 1.75 and 2.
- Prices:

  | Item | Price |
  |---|---|
  | planing_bucket | 3850 |
  | rock_bucket | 4200 |
  | forks | 5000 |
  | loader_planing_bucket | 9000 |
  | loader_rock_bucket | 24000 |
  | rock_claw | 28000 |
  | breaker | 30000 |
  | tiltrotator | 45000 |
  | feeder | 70000 |
  | screener | 80000 |
  | compactor | 140000 |

- Starting kit: binder, tow_eye, winch. Demo fleet: dozer, forward_station, hauler, large_bucket, large_loader, loader_planing_bucket, truck.
- Present in `machines/` but **not** in the ship list: `bandvagn` (articulated tracked carrier, 4 rear seats), `snowmobile`, `flipper`, `flatrack`, `bale_trailer`, `tipping_trailer`, `medium_loader`. They may be upcoming; don't promise them to players. These are file names: the machine in `tipping_trailer.toml` is called `trailer`, so a mod may use the id `tipping_trailer`, as the developers' example does (reported on GitHub).
- `tractor` has no file at all in this build. A map that places one gets "not in this build; left out" in the log.

## Vegetation, trees, props (S)

- Vegetation kinds: grass, hay, heath, ditch, scrub, lawn, flowers. Flower species: lupine, bistort, paintbrush, arnica.
- Tree species: pine, birch, oak.
- Props: `marker_post`, `sign`.
- Blasting (`rock.toml`): 3 charges per belt, 10 m safe distance, 20 s drill.

## Stock sites (S)

- **Valley** has about 4,600 recipe rows. Most use `delete`, `field_move`, `tree`, `tree_brush`, `vegetation` and `rock_brush`.
  - It has 17 `task_add` rows, 13 `mission_set` rows, a `race_track`, a `swamp`, a `spring`, a `forest_floor` and a `weather` row.
  - Task kinds used: blown, clear, cover, crush, drain, gap, laps, pile, rescue, rock, scrub, sold.
  - `site_set` kinds used: byline, layers, water_bake, weather.
- **Flower Hill** is mostly `rock` rows (2157) and keeps a legacy `[mission]` table.
- Native `mission_set` rows use **`title =`** for the mission name, and `task_add` rows use `name =`. The Gorge V3 (our published site) uses the same and shows its titles.

## Exe strings

Read-only:

```powershell
$s=[Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes("<game>\dirttown.exe")); [regex]::Matches($s,'[ -~]{24,400}') | % Value | ? { $_ -match '\[\[?[a-z_]+\]\]?' } | sort -Unique
```

- These strings hold almost every load-time diagnostic, with the reason in plain English. They are the fastest way to learn a field's rule before testing it.
- The engine embeds **Luau** (Roblox's Lua) for mod scripts; see [mods](mods.md#luau-scripts-x).
- Diagnostics also seen:
  - `edit road_set` width must be 1 to 60 m;
  - `[ground] water_texel_m` over the cell size must give 4 or 8 cells a side;
  - a site's `[material.X]` must be listed in `[site] materials`;
  - the hour must be 0 to 24, wetness 0 to 1, and layer density and moisture 0 to 1.
