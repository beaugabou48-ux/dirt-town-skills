# Recipe tools: all 76 seen in real maps

Build 0.2.0 (8bc760ee0dcf). The fields come from a census of 30 site files (stock, Workshop and our own), most used first.

- The uses come from our tests and from the editor's own help, in our words. A use that ends in **(name only)** is read from the tool's name and fields: test it first.
- The game ignores a field it doesn't know without a word. `scripts/check_site.py` names those fields.
- Every row also takes `group` (a label for the editor's history) and `disabled = true` (switched off, not deleted).
- Brushes take `x, z, radius, hardness`, or a stroke `points = [[x, z, weight], …]`.
- The game skips a row it can't read and says so in `dirttown.log` (search for `skipped`).

## Relief

| tool | use | fields |
|---|---|---|
| `heightmap` | relief from a grey PNG (use 16-bit) | at, sz, low, sx, high, file |
| `noise` | fractal noise | z, x, hardness, radius, height, scale, seed, octaves, stencil, layer, curve |
| `erode` | hydraulic erosion; `count` = droplets; hard rock and the brush's edge stop it | z, x, curve, hardness, radius, seed, count |
| `weather` | slumps each material to its repose angle, `passes` times; the brush's rim acts as a wall | z, x, passes, hardness, radius, curve, load_only |
| `raise` | adds material | z, x, hardness, radius, points, thickness, material, yaw_deg, brush, curve |
| `lower` | takes material away, down to the site's floor | z, x, hardness, radius, points, thickness, curve |
| `lift` | raises the ground with its layers, grass and water, and adds no material | z, x, hardness, radius, points, thickness |
| `flatten` | brush to a height | z, x, hardness, radius, height, weight, points, material, slope_z, slope_x, layer, curve |
| `smooth` | brush that smooths | z, x, hardness, radius, weight, points, yaw_deg, brush, density, curve |
| `terrace` | steps of a given height | z, x, curve, hardness, radius, height, weight, points, step |
| `spread` | lays a layer of a given thickness | z, x, hardness, radius, points, thickness, material, curve |
| `profile` | cliffs, banks and faces along a line; `kind` = cliff, ramp, pillar, valley or ridge | height, points, width, kind, seed, offset, margin, face_deg, side, relief_scale, relief, keep_vegetation, round, runout_for, runout, floor_scale, floor_relief, rock_cover, rock_back_deg, blend, material, rock_material, rock_shelf, rock_depth, layer, vary, scale, yaw_deg |
| `spikes` | scattered domes, or narrow towers with `radius = 0`, of a material in a rect; `fraction` = the share of grid squares that get one | at, sz, radius, height, vary, scale, seed, octaves, sx, material, fraction |
| `imprint` | ground dug in a test drive and kept; only the game's own sites can carry one | file, spread |
| `patch` | a small height field of its own over a rect | faces, handles |
| `field_move` | moves a handle of the site's base shape | by, at |
| `field_sharpen` | how sharp a handle of the base shape is: 0 smooth, 1 sharp | sharpness, at |

## Shapes and materials

| tool | use | fields |
|---|---|---|
| `pad` | level platform at an absolute height | at, sz, margin, height, sx |
| `ramp` | a ramp of material | at, sz, height, sx, material |
| `block` | a block of material | material, at, sz, height, sx, layer, yaw_deg, firm |
| `pile` | a heap of material | material, radius, at, height |
| `cover` | surface materials from an index PNG | at, sz, sx, thickness, thicknesses, densities, materials, file |
| `paint` | paints a surface layer | z, x, radius, points, thickness, material, yaw_deg, brush, hardness, taper, density, seed, jitter, curve |
| `stencil_paint` | paints a named zone that tasks can count in | z, x, hardness, radius, value, points |

## Water

| tool | use | fields |
|---|---|---|
| `water_level` | fills to an absolute level in a disc | z, x, radius, height |
| `pond` | a pond to an absolute level | level, radius, at |
| `spring` | water in (`rate`, m³/s) or a held level (`height`; far below ground = a drain); `closed_edge` = metres around it where the map's edge lets no water out | z, x, radius, rate, height, closed_edge |
| `water_pour` | adds water under a brush | z, x, hardness, radius, points, thickness |

## Roads and tracks

| tool | use | fields |
|---|---|---|
| `road` | a road with a graded bench | grade, smooth, margin, layers, points, width, firm, ditch, branch, profile, strips |
| `road_set` | changes a road | grade, smooth, margin, layers, ditch, width, firm, strips, profile |
| `road_delete` | removes a road |  |
| `road_give_way` | who yields at a road's start or end | give_way, kind |
| `road_markings` | the painted lines, such as `centre` | markings |
| `road_wear` | ruts, potholes and faded paint with a brush; `strength` 1 = fully worn | z, x, hardness, radius, points, strength |
| `road_wear_set` | the wear of a whole road, 0 to 1 | wear |
| `race_track` | a race track of a colour | kind, points |
| `node_move` | moves a road point | at, to |
| `node_extend` | adds a point at the end | at, to |
| `node_insert` | adds a point between | at |
| `node_delete` | removes a point | at |
| `node_join` | joins two ends | at, to, with |
| `node_lift` | raises a point | at, height |
| `node_grade` | sets the slope at a point | at, slope |
| `node_tangent` | sets the curve at a point | at, to, side |
| `lot` | a car park with 3 corners or more, dirt or paved | points, surface |

## Plants and trees

| tool | use | fields |
|---|---|---|
| `vegetation_cover` | plants from an index PNG; `amounts` = share of cells, `worn` 0 whole to 6 nearly bare | at, sz, vary, scale, seed, veg_kind, octaves, sx, amounts, worn, file, kinds |
| `vegetation` | plants with a brush | z, x, hardness, radius, points, kinds, strength, slope_max_deg, yaw_deg, brush, kind, layer, seed, jitter, slope_min_deg, stencil, curve |
| `vegetation_thin` | removes plants with a brush | z, x, hardness, radius, points, kinds, strength, slope_max_deg, curve |
| `trees` | a group of trees; `count` = tries, and steep or masked spots lose some | at, radius, seed, slope_max_deg, count |
| `tree` | one tree | z, x, scale, species, seed, rot |
| `tree_brush` | trees with a brush | z, x, hardness, radius, seed, points, kinds, strength, scale |
| `tree_thin` | removes trees with a brush | z, x, hardness, radius, seed, points, kinds, strength |
| `thin` | thins trees inside an outline; `keep` = share kept, `feather` = width of the soft edge | feather, scale, vary, seed, points, octaves, keep |
| `forest_floor` | a whole forest ground: hummocks, scrub, rocks, topsoil | road_fade, spacing, density, hummock_radius, scrub, octaves, rock_half_max, topsoil, scrub_band, rise_edge, rock_sink, hardness, vary, scale, rise_scale, rise_shore, rock_half_min, rise_vary, rise_height, scrub_on, rock_moss, hummock_fraction, z, hummock_height, floor_band, radius, material, floor_on, heath, x, rocks, seed, slope_max_deg, stencil, stencil_invert |
| `swamp` | a swamp with sedge and tussocks | density, tussock_height, min_depth, rim, shore, tussock_fraction, sedge_depth, reach, hardness, bed, baked, z, radius, material, tussock_radius, basin, x, sedge, height, seed |

## Rocks and props

| tool | use | fields |
|---|---|---|
| `rock` | one boulder; `moss` 0 to 1 | z, x, half, y, rot, variant, moss, seed |
| `rock_brush` | boulders with a brush | z, x, half_max, hardness, seed, radius, size_on, half_min, strength, half, moss, sink, pile, darts, weight |
| `rock_move` | moves a boulder | z, x, y, rot, to |
| `prop` | a stock prop by name | name, x, z, yaw_deg, lift |

## Machines

| tool | use | fields |
|---|---|---|
| `machine` | **adds** one machine; the second of a class is named `truck_2`; `locked` = a reason that keeps players out | name, x, z, yaw_deg, locked, pose |
| `spawn` | **sets the start** of one machine that a row already added, by name; `own = "owned"` makes it the player's from the start | z, x, yaw_deg, machine, own, forward_station, carried, attachment |
| `attachment` | a stock attachment, the forward station included (tested) | yaw_deg, name, x, z |
| `spawn_delete` | removes a spawn | machine |

## Missions and camera

| tool | use | fields |
|---|---|---|
| `task_add` | a task, see [missions](missions.md) | name, kind, x, z, pay, sz, sx, yaw_deg, mission, sheet, material, machine, share, tonnes, bill, radius, height, count, depth, stencil, half_min, tolerance, also, spoiled, to, step, track, length, lost, lost_achievement, purity, water_reach |
| `task_set` | changes a task | name, bill, kind, sheet, pay, machine, x, z, material, sz, tonnes, sx, yaw_deg, width |
| `task_move` | moves a task | pos, mission |
| `task_delete` | removes a task | mission |
| `mission_set` | a mission's words | done, brief, title, kind, mission, tracked |
| `mission_delete` | removes a mission | kind, mission |
| `ride_key_add` | a camera key of the briefing ride; its words go in `text` | pos, ride_tick, look, fov, text |
| `ride_key_set` | changes a camera key | pos, fov, ride_tick, look, text, flow_out, flow_in, ease, clamped |
| `ride_key_delete` | removes a camera key |  |
| `view_set` | the start view | z, x, pitch_deg, y, yaw_deg |

## Site

| tool | use | fields |
|---|---|---|
| `site_set` | site settings; `kind` = weather, layers, field, water, bedding, shore, rim, stands, rocks… | kind, wetness, season, temperature_c, hour, thicknesses, densities, materials, moistures, text, on, seed, width, material, height, spacing, datum, bedded, dip_deg, strike_deg, vary, scale, octaves, thickness, depth, half_max, sink, half_min, file, count, sharpness, level, minutes |
| `site_rect` | the map's outline, two corners in metres: `rect = [x0, z0, x1, z1]`; it replaces the size in `[site]` | rect |
| `delete` | removes a tree or rock by `kind` | z, x, kind |

## Defaults and limits read from the game's messages (not tested one by one)

- `profile`: width 6, margin 4, face_deg 80 (kept within 45..89.5), relief_scale 4, floor_scale 8, rock_cover 0.5. rock_shelf and rock_depth are at most 30, rock_back_deg stays within 30..85.
- `trees`: count 20, slope_max_deg 30. Rock rows: half_min 0.3, half_max 1.2.
- `spring`: depth 2. `load_only` works on `weather` and `erode` only.
- These no longer do anything: prop_line, node_pole, building_add / set / delete, findings, stones (the tool, not the task).

## Rows that place machines

One station and two loaders, the second left out on the site for the player to find:

```toml
{ tool = "attachment", name = "forward_station", x = 136.0, z = 118.0, yaw_deg = 270 },
{ tool = "machine", name = "large_loader", x = 118.0, z = 128.0, yaw_deg = 90 },
{ tool = "machine", name = "large_loader", x = 180.0, z = 90.0, yaw_deg = 0 },
{ tool = "spawn", machine = "large_loader", x = 118.0, z = 128.0, yaw_deg = 90, own = "owned" },
{ tool = "spawn", machine = "large_loader_2", x = 180.0, z = 90.0, yaw_deg = 0, own = "world" },
```

- One `machine` row for each machine, then one `spawn` row for each name. Two `spawn` rows for the same name move the same machine.
- What we know about a `machine` row with no `spawn` row is mixed: players drove a hauler and a dozer set that way on one map, and F did nothing at a loader's cab on another. Add the `spawn` row.
- `tractor` is left out: the shipped game has none.

A mod item cannot be placed by a recipe ("no machine class called …"). Players buy it at the forward station.
