# Missions: the 24 task kinds and their fields

Evidence:
- **G shows** = we loaded it and its row shows in game. None of these was played to the end by us.
- **M** = used in a stock or Workshop map.
- **S** = seen in the stock maps' own files.
- **E** = from the editor's own help, in our words.
- **X** = read from the game's own messages only.

Build 0.2.0 (8bc760ee0dcf), 22 Dec 2026.

## How a mission is made

- **A mission is its tasks.** The first `task_add` with `mission = n` creates mission n, then `mission_set` gives it its words. A row with no `mission` belongs to mission 0.
- Order of the rows: the mission's first task, then its `mission_set`, then its other tasks. All `ride_key_add` rows go last.
- Task ids run across the whole site: `task:0`, `task:1`, … A gap makes the game skip the row.
- A site has one briefing ride and one road goal, both mission 0's (X).
- Test from a **New** game. A task that is already true at the start completes at once.

Two tasks that load and show in game (not played to the end):

```toml
{ tool = "task_add", id = "task:0", kind = "reach", name = "river flat", sheet = "Bring the dozer down the haul road to the river flat", machine = "dozer", x = 266.0, z = 802.0, radius = 15 },
{ tool = "mission_set", kind = "mission", title = "River camp", brief = "Take the dozer down the haul road, then level a pad for the camp.", done = "The camp pad is level." },
{ tool = "task_add", id = "task:1", kind = "level", name = "camp pad", sheet = "Level the camp pad at 32.0 m, {}", x = 234.0, z = 830.0, sx = 36, sz = 28, yaw_deg = 0, height = 32.0, tolerance = 0.15, share = 0.8, pay = 15000 },
```

A second mission on the same site, and one key of the briefing ride, with its line:

```toml
{ tool = "task_add", mission = 1, id = "task:2", kind = "rescue", name = "forest basin", pay = 12000, machine = "compactor", x = 860.2, z = 369.8, sx = 14, sz = 14, yaw_deg = 0 },
{ tool = "mission_set", mission = 1, kind = "mission", title = "The Roller", brief = "The roller is stuck on the slope. Bring it out.", done = "The roller is free." },
{ tool = "ride_key_add", ride_tick = 30, pos = [40, 147.6, 300], look = [85, 98.1, 335], fov = 55, text = "This valley has been closed since the spring flood." },
```

## mission_set fields

| field | meaning |
|---|---|
| `kind` | `"mission"` for the words, `"road"` for the road goal |
| `mission` | its number (left out = 0) |
| `title` | the job's name in the menu and on the sheet. Not `name`: the game doesn't read it here (X) |
| `brief`, `done` | the text before, and the text once every task is done |
| `tracked` | on screen at the start of play |
| road goal only (E) | `from`, `to` (world x, z) · `width` (least width) · `window` (the distance a grade is measured over) · `from_reach` (radius that counts as road at the start) · `to_reach` (how near the end the road must come) |

## Fields every task has

| field | meaning |
|---|---|
| `id`, `kind`, `mission` | `"task:N"`, one of the kinds below, its mission |
| `name` | the row's name |
| `sheet` | the row during play. **`{}` becomes the live figures**, such as "21 % level". Without `{}` no figure shows |
| `bill` | the row on the done sheet |
| `pay` | credits paid **to each player**. Changing it does not break saves (X) |

**The rect** used by many kinds: `x`, `z` (centre, in metres), `sx`, `sz` (lengths), `yaw_deg`. `stencil` limits the count to a painted zone inside it (drain, cover, scrub and clear only).

## The kinds

Defaults are in brackets. The `seen` column says where the kind is used.

| kind | done when | fields | seen |
|---|---|---|---|
| `reach` | its machine stopped within the radius | machine, x, z, radius (8) | G shows, M |
| `find` | a player has sat in its machine | machine: a class name asks for **every** machine of that class, a numbered name (`dozer_2`) for that one (E) | M |
| `jump` | its machine flew over water, dry ground to dry ground | machine, width (3; 0 = any width, E) | M |
| `gap` | its machine flew across the strip's narrower side and stands on its wheels | machine (a class name counts any of that class, E), rect | M |
| `drop` | a machine fell that height in one flight, from its highest point since it last stood (E) | machine (empty = any), height | X |
| `rescue` | its machine stands **outside** the rect, however it got there. Until then, sitting in it doesn't add it to the forward station (E) | machine, rect | M |
| `track` | a loop of track flags of that length stands | length (200) | X |
| `laps` | its count of laps on its track | track (a colour, empty = any), length (the shortest course that counts, E), count | M |
| `sold` | its tonnes sold at a selling point, whole or as fines | material, tonnes | M |
| `crush` | its tonnes through a crusher | material (empty = all), tonnes | M |
| `blast` | its count of detonations broke its material | material, count | M |
| `fill` | its material stands in the rect, by weight | rect, material, tonnes | M |
| `level` | a share of the rect is level at its height | rect, height (absolute, world metres), tolerance (0.15), share (0.9). `material` + `depth` make it a pad of that material: depth is read at the top of each spot, and `purity` is the least share of it there (E) | G shows, M |
| `strip` | a share of the rect has its material nearly gone | rect, material, tolerance, share | M |
| `blown` | a share of its material above a height is gone | rect, material, height, share | M |
| `pile` | a pile of its material stands on the authored ground, stage by stage | rect, material, also, height (first stage), to (last), step (1), purity (1), spoiled (0.25), share | M |
| `cover` | its area is covered by nothing but its material, at any depth in the column (E) | rect, material, depth, purity, share, stencil, water_reach | M |
| `scrub` | a share of the rect is bare of plants | rect, share, stencil, water_reach | M |
| `clear` | no tree or felled wood is left, nor stones if asked. With a `stencil`, stones still count over the whole rect (E) | rect, material (soil to strip too), also, tolerance, share, stencil, stones, half_min, protected_trees, water_reach | M |
| `drain` | a share of the rect's authored water is dry | rect, depth (0.1), share, stencil | M |
| `island` | the river closes round the dry ground at its centre | x, z, radius, depth | X |
| `rock` | `count` of the site's rocks of that size rest **in** the rect: bring them there | rect, half_min (1), count, lost | M |
| `stones` | no rock of that size is **left in** the rect: clear them out | rect, half_min (half the size: 0.15 is a 30 cm stone, E), protected_stones | M |
| `todo` | never: the game reads nothing for it | name | X |

`water_reach` is how many metres out from the shore still count; Valley's beach uses 2. Under 0, every spot counts (E).

**A task names a machine the way a `spawn` row does:** `truck` is the first of its class, `truck_2` the second `machine` row of that class. If the machine isn't on the site, the task is dropped with the rest of its mission.

## The briefing ride (`ride_key_add`, E)

- A key has a `ride_tick` (60 a second), and a view (`pos`, `look`, `fov`), a line of words (`text`), or both.
- **The words go in `text`, never `say`.** `say` belongs to the old `[[mission.ride.key]]` tables. In a recipe row the game ignores it without a word in the log: one of our published maps had a silent intro (G).
- The ride **stops on each `text` line** until the player's OK (G: the log says `brief: says "…"`).
- The last key sets how long the ride is.
- `ease` is how the camera goes to the next key: cut, linear or smooth.

## Lessons from the stock missions (S)

- **Make the player build the means.** A jump asks for a kicker that nobody has built yet.
- **Hide the reward.** Flower Hill's truck stands far from the start, and finding it is part of the job.
- **Set `half_min` high enough** that gravel and small stones don't count. For boulders, about 1.5.
- Make each job teach one skill, and let the next one use it.

## Choosing a kind

| the job | kind |
|---|---|
| deliver a machine somewhere | `reach` |
| bring a boulder somewhere | `rock` with `count = 1` |
| get a stuck machine out | `rescue` |
| a gravel pad | `level` with `material = "gravel"` and `depth` |
| a stockpile | `pile`, or `fill` when only the weight counts |
| clear a road | `stones` for boulders, `clear` for trees |
| produce and sell | `crush`, then `sold` |
