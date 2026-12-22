# Field rules from building and publishing maps

These rules come from building The Gorge (V1–V3, published on the Workshop) and from test sites. They are **G** (seen in game) unless marked.

## Files, log, cache

- An editor site lives in `%APPDATA%\Dirt Town\<steam id>\sites\<Name>\<Name>.toml`.
  - The folder name **must** match the file name, or the site doesn't show in the menu.
  - A hand-made TOML dropped there loads. Images sit beside it and are named by relative file name.
- Deleting a site from the menu deletes the TOML **and** its save, and Steam Cloud syncs the deletion. Keep a spare backup of every site; the game also rewrites numbers on save.
- After loading a hand-edited site, search `dirttown.log` (and `<steam id>\log\run.<date>.log`) for **`skipped`**. Every rejected row is listed with its reason.
- **`scripts/check_site.py <site folder>`** finds most of these rows without the game.
- A `machine` row adds a machine; a `spawn` row only sets the start of one that a `machine` row added, in any order in the file. Without the `machine` row the spawn is dropped, and so are the tasks that name that machine. One of our own published maps lost its whole mission this way.
- **A field the game doesn't know is ignored without a word in the log.** The same map wrote its intro lines in `say` instead of `text`, and nobody ever saw them. Copy field names from a stock map or from [recipe tools](recipe-tools.md), never from memory.
- The 16 MB limit is on the site file once packed. Images beside it don't count (X).
- The game caches sites. After an edit, quit to desktop, restart, and start a **New** game on the site.

## Terrain and cover

1. **Use the same cover thickness for every material.** Different `thicknesses` make steps at every material border, which show as a sawtooth of spikes along road and pad edges.
2. Use a cover thick enough to hide the layer under it, about 1.5–2 m. A thin cover on stepped terrain shows brown stripes. When you thicken the cover, raise every `water_level` by the same amount.
3. **8-bit heightmaps make terraces.** Each grey level is a step of (high−low)/255 m, which shows as waves on slopes and ledges on sand. Use 16-bit PNGs, or add a fine residual heightmap. Smooth the combined height, not one image.
4. Set `scrub` vegetation on gravel and sand to 0, or seedlings cover pads and roads.
5. A `forest_floor` island `rise_height` of 1.7 puts brown rings around every clump. About 0.5 looks right.
6. Recipe water flows only over terrain. A road fill across a stream is a dam, and no recipe row makes a culvert.
   - Use a ford (the road dips to the bed, approaches ≤10 %), a gap, or a bridge.
   - A player can also lay a stock creek `pipe` or `pipe_small` in game and cover it (see [stock data](stock-data.md#roads-s-roadstoml)).

## Missions

Missions are recipe rows: `task_add`, `mission_set` and `ride_key_*`.

- Task ids are **sequential across the whole site**: `task:0`, `task:1`, … A first id of `task:10` is skipped ("the next is task:0").
- A task dropped for its content uses up no number, so every later task of that mission is dropped too. Other missions are read on their own.
- The first `task_add` without `mission=` creates mission 0. Each `mission_set` comes **after** its mission's first task.
- `ride_key_*` rows (the intro camera ride) need an existing mission, so put all tasks before them.
- Mission name: `mission_set … title = "…"`. Task label: `task_add … name = "…"`.
  - Both stock Valley and The Gorge V3 use `title` for missions.
  - An earlier note said "`name`, not `title`". That was wrong: the game doesn't read `name` there. A job that shows as "untitled job" has no `title`, or its `mission_set` was skipped.
- A rescue task reads "<Machine> out of the <name>", so name it after a place ("gorge", "forest basin").
- A rescue whose machine already stands at the goal completes at once. Test every job from a New game.
- All 24 task kinds, with fields and defaults: [missions](missions.md).
  - `rock` counts the rocks brought to rest in a rectangle (`count`, `half_min`); `stones` wants them all cleared out of it.
  - `crush` counts the tonnes through a crusher.
  - `sold` counts a material sold whole or as fines.
  - `level`'s `height` is in world metres, the same scale as `pad` and `water_level` (from the editor's own help; not checked in game).
- Stencils (named zones painted in the editor) feed tasks such as "clear under stencil beach".
- Attachments work like machines: the `attachment` row adds a wheeled crusher or a breaker, and a `spawn` row sets its start. Stock Valley writes both for each.

## Publishing a site

- Publish only from the game's own menu, with the user's go-ahead.
- Workshop description and screenshots are set on the Steam item page.
- A save taken from a Workshop world may be published only if what was built on it is the player's own work (X).
