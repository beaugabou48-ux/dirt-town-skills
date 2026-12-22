# Workshop mods (machines and items)

Evidence: **G** = tested in game and read in `dirttown.log`; **X** = read from `dirttown.exe` strings (0.2.0 a6b08be93651, staging3, Dec 2026); **S** = stock `data.pack` files. Recheck X claims after each update.

## Rules for the author

- Make native **format-2 Workshop mods** only. No Nexus or external loaders, and never override stock files or textures: a mod must stand on its own.
- Publish only your own work. The game warns that copies of someone else's mod are removed (X). Never copy or convert a third-party model, including one made with AI tools whose author forbids it.
- Mods load **only at game start** (G). After every change, quit the game, start it again, and read the log.
- `dt_check`-style offline validators miss many load limits. The log is the truth: search it for `mod:` and for the item id (G).

## Folder

`%APPDATA%\Dirt Town\<steam id>\mods\<mod id>\` (G):

```toml
# mod.toml
format = 2
id = "mtb"
name = "Mountain Bike"
version = 1

[[item]]
id = "mtb"
file = "mtb.toml"
```

- One item TOML per `[[item]]`, plus its `.mesh`, an optional `rig.toml` and an optional `<item id>.jpg` (420×420) for the station and the Workshop picture.
- Scripts are plain `.luau` files in the mod folder (X).
- **`workshop.toml`** is written by the game at publish: `item = <workshop id>`, `version`, `hash`. It links the folder to its Workshop item.
  - To update a published mod, empty the folder **except `workshop.toml`**, copy the new files in, and raise `version` in `mod.toml` above the published one. Then press UPDATE WORKSHOP on the game's MODS page.
  - Deleting the folder and publishing again creates a duplicate item (G).
- Log success lines: `mod: loaded '<id>'` and `station: lists mod item '<id>' as a vehicle` (G).

## Sections an item reads (X)

`name, [scripts], [tune], [model], [[body]], [[joint]], [[plane]], [[ram]], [[steer]], [[roll_spring]], [[track_pair]], [wheels], [[axle]], [[bogie]], [[seat]], [[passenger_seat]], [winch], [deck], [bracket], [coupler], [hooks], [s_pins], [drawbar], [bucket], [catch], [[control]], [[filter]], [[engine]], [[pump]], [[hydrostatic_drive]], [[wheel_drive]], [[road_drive]], [[grade_hold]], [[hitch]], [[container]], [[tailgate]], [[recovery]], [rings], [[lamp]], [wipers], [exhaust], [warning_light], [[tell_tale]], [[hose]], [hose_look], [[key_fob]], [[driver]], [[screen]], [[light_bar]], [[engine_voice]], [[pump_voice]], [[track_voice]], [[klonk]], [[horn]], [[bed_voice]], [[jolt_voice]], [[drive_voice]], [[ram_voice]]`

To list every diagnostic yourself, use the strings command in [stock data](stock-data.md#exe-strings).

## Luau scripts (X)

- `[scripts]` names up to three files: `step` (runs where the machine is simulated: `step(dt)`), `render` (runs on every game that shows it: `render(dt)`), and `cab` (runs only when the eye is in its cab: `cab(dt, fresh)`). An attachment has no seat, so it has no cab script.
- `[tune]` holds named numbers a script reads as `tune.<name>`.
- API names seen: `machine.grade/ram/lamp/beacon/brake_share/occupied/pressed/stalled/toast/spec/toml/track_speed/hands/lever/chains/chain_pull`, `Ram:ask/command/float`, `Part:turn/roll`, `Body:asleep/contacts/touching`, `Voice:hit/land/load/wiggle`, `cab.fov_deg/look_deg/pitch_deg`.
- A joint axis marked `set = true` needs a step script, because only the script moves it.
- The sandbox has no file access (G).

## Load limits (G unless marked)

| Field | Accepted |
|---|---|
| `[wheels] tyre_pressure` | 10..2000 |
| `[[axle]] track` | above 0.2 up to 10 (0.2 refused, 0.21 accepted) |
| `[[wheel_drive]] rimpull` | 1000..2e6 |
| `[[ram]] force` / `damping` | 1..1e7 / 0..10 |
| `[[engine_voice]] cylinders` | 1..8 (a synth voice works without samples) |
| articulation `[[joint]]` | exactly 2 axes. For a steering head, add a tiny roll axis of ±1°. |
| `[[bogie]]` | needs `pitch_max_deg` and a rate; exactly 2 axle lines; `roll_spring` only on the first axle line |
| coordinates | within ±20 m. Extra collision boxes sit above the first box's bottom and its nose chamfer. |
| mesh file | ≤16 MiB |
| `[[light_bar]]` | ≤16 per machine (X) |
| `[[lamp]]` | only the first 64 hold a steady reversing light (X) |
| `[[drive]]` range | (0, 1] (X) |
| `[[tracks]]` | width ≥ one cell; at least one lane (X) |
| `[wheels] rim_radius` | below `radius`: the tyre's give runs from tread to rim (X) |

Accepted values seen: ram inertia 80000; solver velocity_steps 120 and position_steps 30.

## Wheels, rig and mesh

- Wheels are numbered by `[[axle]]` order, **right (−x) wheel first**. `rig.toml` maps a mesh part to each wheel with `[[road_wheel]] part = "...", wheel = n`. An unmapped wheel is invisible, and that is how a hidden outrigger wheel works.
- A wheel part's pivot must equal the physical hub position. The geometry may sit off it along the axle.
- Mesh pipeline: model in Blender, export an OBJ in game axes (+x left, +y up, +z forward; the Blender export uses `forward_axis="NEGATIVE_Z", up_axis="Y"`), convert with `dt_mesh.py obj <obj> <mesh> --pivot "part=x,y,z"`, then validate.
- `[model] axes` may instead name the model's +x/+y/+z as forward, back, left, right, up or down. They must form a right-handed turn, not a mirror (X).
- Body shapes: `box`, `profile` (up to 17 [height, depth] points, extruded along x by width), and `hopper`. `hull = true` makes the body rest on soil as a solid (G).

## Two-wheelers

Stock `dirtbike.toml` (and `snowmobile.toml`) is a dedicated `[dirtbike]` table driven by the game's own balance and rider code (lean, tip, endo, dab and kick-start). A mod item cannot use it (S, G). A mod "bicycle" must stand on hidden outrigger wheels: a track ≥0.21 with only one wheel of each axle drawn. It rides like a narrow quad.

## Placement limits of mod items (G)

- A mod item appears on the station only as a `[hooks]` attachment (it needs `bar` in `[hooks]`), or as a vehicle. Site recipes and the editor cannot place mod items.
- **One of each mod item per site** ("yours is on the site already"). Ship repeated pieces under different ids.
- Water-passing pipes are hard-coded to stock `pipe` / `pipe_small`. A mod item cannot carry water.
- `[[recovery]] drawn = false` hides the ring, but chains still hook to it.

## Trailers and hitches (staging, X then partly G)

- An item with `[drawbar]` is a trailer. It may carry only name, `[model]`, `[[body]]`, `[[joint]]`, `[[ram]]`, `[[container]]`, `[wheels]`, `[[axle]]`, `[[bogie]]` and `[[recovery]]`. It has no seat; it is worked from the tow vehicle.
- `[drawbar]` keys: eye, reach, reach_y, draw_rate, yaw/pitch/roll_max_deg, drawbar_half/at, jack_half/at, leg_travel, leg_rate, brake_torque, outlets, leg_part.
  - Its frame origin is on the ground under the middle of the single axle line.
  - The root body states no center_of_mass, and the eye and jack stand ahead of the axle.
- Drawbar kinds: `trailer`, `bale_trailer`, `forward_station`, `wheeled_crusher`, `screener` (S: `machines/trailers.toml`).
  - A tow vehicle's `[[hitch]]` sets name, body, at, ask_reach, keep_reach, couple, unseated, brake, outlet and `takes = [kinds]`.
  - One hitch per machine, and the machine needs a seat.
- Stock reference: `tipping_trailer.toml` has a frame of 1300 kg, an eye at z 4.05, a bed of 700 kg that tips 50° at 3.5°/s with 250 kN·m of torque, and a six-stage ram.
