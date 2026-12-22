# Workshop mods (machines, items, trailers)

Evidence:
- **G** = tested in game and read in `dirttown.log`.
- **X** = read from `dirttown.exe` messages.
- **D** = from the developers' mod guide, as reported by jbeck1563 on GitHub. We haven't read that guide ourselves.
- **S** = the game's own data files.

Build: **0.2.0 (8bc760ee0dcf)**, measured on 21 and 22 Dec 2026. It was first on the staging3 branch and is now the public build (Steam build 27535554). Field rules change between builds, so recheck after each update.

## Rules for the author

- Make native **format-2 Workshop mods** only. No external loaders, and never override stock files or textures: a mod must stand on its own.
- Publish only your own work. The game removes copies of someone else's mod (X). Never copy or convert a third-party model.
- Mods load at game start, and again at the **main menu** (G: `main menu: mods read again` in the log, with a mod refused and then loaded in one run). After a change, leave the site to the main menu, open MODS, press **reload**, and read the log. Mods are never read while a site is open (D). Restart if in doubt.
- **Before each reload, run `scripts/check_mod.py <mod folder>`** (Python 3.11+). It lists the errors it knows, all at once, using the ranges below. On 200 mods broken at random it caught 146 of the 158 the game refused (92%), with no false alarm. The 12 it missed were added since.
- The game refuses a mod at its **first** error and says why, often with the allowed range (G), for example: `mod: refused …\mods\x: item.toml: [wheels] radius = 5 is outside 0.05..3`. Fix one line, reload, and repeat. No offline checker knows every rule, so the log is the truth.

## Folder and mod.toml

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

`mod.toml` rules (G):
- `format` must be 2.
- `name` is 1 to 64 bytes.
- `version` is a whole number from 0 to 2147483647.
- Unknown keys are refused.
- **Unknown keys are refused in item files and `rig.toml` too**, in every section and inside its tables. One typo refuses the mod.
- **Mod and item ids** are 1 to 32 characters, start with a letter a-z and hold only `a-z`, `0-9` and `_` (X). They must not end in `_` + digits, because `kind_2` is the second machine of a kind (G).

Files:
- One item TOML per `[[item]]`, plus its `.mesh` and an optional `rig.toml`, all in one flat folder with no subfolders (D). At most 32 items (D).
- **No pictures to make.** The game draws each item itself, for the station and the Workshop. It did so even for our items that had an `<item id>.jpg` beside them (G), and that file is ignored (D). The Workshop thumbnail is the picture of the first `[[item]]` (D), so put the one you want shown first.
- Scripts are plain `.luau` files in the mod folder.
- Sounds are `.wav`, **16-bit PCM, mono**, with names of 5 to 64 bytes (X), 8000 to 96000 Hz (X, D) and 0.05 to 60 s (D).
- **Size limits** (D; the same numbers stand in the program): `mod.toml` 64 KB, item file 256 KB, script 64 KB, `.mesh` 16 MB, `.coarse` 8 MB, walk and rig files 1 MB, a `.wav` 4 MB, an item's sounds 64 files and 16 MB, the whole mod 256 MB.

Publishing:
- **`workshop.toml`** is written by the game at publish (`item = <workshop id>`, `version`, `hash`). It links the folder to its Workshop item.
  - To update, empty the folder **except `workshop.toml`**, copy the new files in, raise `version` above the published one, then press UPDATE WORKSHOP.
  - Deleting the folder and publishing again creates a duplicate item.
- **Branches and previews (X):**
  - Updating a mod from a test branch (staging, playtest) also sends it to players on the default branch, and it breaks for them if it uses features their build lacks.
  - Use **Publish preview** instead. It creates a separate Workshop item that only players on that build or newer can use; on older builds it stays inactive.
  - The game adds `needs_build` to the **uploaded** `mod.toml` of a preview, and leaves your folder alone (D). Never write it in your own `mod.toml`: the preview is then refused (X). In a preview you downloaded it is normal.
- Log success lines: `mod: loaded '<id>'` and `station: lists mod item '<id>' as a vehicle` (or `as a trailer`, `as an attachment`) (G).

## Sections an item reads (X)

`name, [scripts], [tune], [model], [[body]], [[joint]], [[plane]], [[ram]], [[steer]], [[roll_spring]], [[track_pair]], [wheels], [[axle]], [[bogie]], [[seat]], [[passenger_seat]], [winch], [deck], [bracket], [coupler], [hooks], [s_pins], [tow_eye], [bucket], [catch], [[control]], [[panel]], [[filter]], [[engine]], [[pump]], [[hydrostatic_drive]], [[wheel_drive]], [[road_drive]], [[grade_hold]], [[hitch]], [[container]], [[belt]], [[intake]], [[shaker]], [[jaw]], [[value]], [[tailgate]], [[recovery]], [rings], [[lamp]], [wipers], [exhaust], [warning_light], [[tell_tale]], [[hose]], [hose_look], [[key_fob]], [[driver]], [[screen]], [[light_bar]], [[engine_voice]], [[pump_voice]], [[track_voice]], [[klonk]], [[horn]], [[bed_voice]], [[jolt_voice]], [[drive_voice]], [[ram_voice]], [[loop_voice]]`

An unknown key anywhere is refused with the list of accepted keys. To list every diagnostic yourself, use the strings command in [stock data](stock-data.md#exe-strings).

## Luau scripts (X)

- `[scripts]` names up to three files:
  - `step`: runs where the machine is simulated, as `step(dt)` plus `start(how)`;
  - `render`: runs on every game that shows the machine, as `render(dt)`;
  - `cab`: runs only when the eye is in the cab, as `cab(dt, fresh)`.
  - An attachment has no seat, so it has no cab script.
- `[tune]` holds named numbers, read as `tune.<name>`.
- The calls, their rules and an example are in [Luau](luau.md). Short list:
  - `machine.*`: grade, ram, lamp, beacon, brake_share, occupied, pressed, stalled, toast, spec, toml, track_speed, hands, lever, chains, chain_pull, belt, latch, worked, joint_load, release;
  - `Ram:ask/command/float`; `Part:turn/roll`; `Body:asleep/contacts/touching/bears/carry`;
  - `Voice:hit/land/load/wiggle/play`; `Belt:run`; `Intake:run`; `Shaker:run`; `Jaw:run`; `Value:set`;
  - `cab.fov_deg/look_deg/pitch_deg`.
- A joint axis with `set = true`, and every `[[belt]]`, `[[intake]]`, `[[shaker]]`, `[[jaw]]` and `[[value]]`, needs a step script; nothing else moves them.
- The sandbox has no file access (G).

## Field ranges (G, measured with one test mod per field)

| Section | Field: range |
|---|---|
| `[wheels]` | radius 0.05..3 · width 0.05..3 · mass 1..10000 · suspension_min/max 0..2 (min ≤ max) · suspension_freq 0.1..20 · suspension_damping 0..5 · tyre_freq 0.1..20 · tyre_damping 0..5 · ride_damping 0..2 · rim_radius 0.01..3 (under radius) · friction 0.1..3 · longitudinal/lateral_friction 0.1..5 · wear whole 0..7 · tyre_pressure 10..2000 · shear_gain 0.1..10 · slide_shear 0..10 · rolling_resistance 0..0.3 · compact_depth 0.02..2 · brake_torque 1..1e6 (**towed items only**) |
| `[[axle]]` | y, z −20..20 · track above 0.2, up to 10 |
| `[[body]]` | mass 5..100000 · roll_mass 5..100000 · friction 0..2 · grip_friction 0..20 · damping `{ linear 0..2, angular 0..2 }` · center_of_mass −20..20 · inertia_box halves 0.01..20 · nose { rise, run } 0.01..10 |
| `[[joint]]` hinge | min_deg/max_deg −360..360, at most 350° apart (or `turns = true`) · start_deg within [min, max] · no hz/damping keys |
| `[[joint]]` articulation | exactly 2 axes; axis hz 0.1..100, damping 0..10, min_deg/max_deg −175..175 |
| `[[seat]]` | fov_deg 20..120 · spring hz 0.1..20, damping 0..5, travel 0..0.5 |
| `[[engine]]` | start_s 0..5 · idle_rpm 300..5000 · rated_rpm 500..10000 · power 1000..2e6 W |
| `[[wheel_drive]]` | rimpull 1000..2e6 · rise_s 0..5 · brake_rise_s 0..5 · climb_boost 0..10 · top_speed 0.1..60 m/s · engine_brake 0..1 · engine_drag 0..2e6 · engine_drag_speed 0.01..20 · engine_drag_downshift 0.01..1 · shuttle_brake 0..1 · stall_rpm 0..10000 · differential_ratio 0.1..200 |
| `[[steer]]` | torque 1..1e8 · rate_deg 0.1..360 |
| `[[ram]]` | force 1..1e7 · damping 0..10 · rate_deg 0.1..360 · lever 0.01..20 · inertia 0.01..1e7 · rise_s 0..5 · float_relief 1..1e7 · grip_hold_deg 0..20 · hung_reach 0.01..20 |
| `[[pump]]` | relief_load 0..10 · power 1..1e8 · swash_s 0..5 |
| `[[engine_voice]]` | gain 0..20 · load_lift 0..1 · cab_fan 0..10 · cylinders whole 1..8 · strokes 2 or 4 · pipe_m, muffler_m, stack_m 0.05..20 · muffler_area 0..100 · packing_hz, outlet_hz 10..24000 · knock 0..20 |
| `[[bogie]]` | pitch_max_deg 0..60 · rate 0.01..10 |
| `[hooks]` | ear_x 0.01..5 · seat_radius 0.005..1 |
| `[tow_eye]` | reach, reach_y 0.01..2 · draw_rate 0.01..5 · yaw/pitch/roll_max_deg 1..89 |

Pairing rules (G):
- `[[ram]]` takes `relief` or `force`, not both.
- `float_damping` needs `float_carry`.
- `own_flow` is true or false.
- A ram's speed is `rate` (m/s) on a slider and `rate_deg` on a hinge, a gimbal or an articulation axis. A hand ram follows the same rule (D).
- `[[wheel_drive]] stall_rpm` is 0, or between its engine's `idle_rpm` and `rated_rpm` (X).
- An `[[engine]]` has a `seat` **or** a `run` signal, not both, and one of the two is required. With no drive it states no `power` (X).
  - A trailer without a seat loads with `run = "<control>.value"`, a panel's toggle (G: loads, not run in play yet).
  - A `[[seat]]` needs an `[[engine]]`, not the other way round.

**Counts per item (G):**

| row | most |
|---|---|
| boxes per body | 64 |
| `[[recovery]]` | 16 |
| `[[lamp]]` | 64 |
| `[[light_bar]]` | 16 |
| `[[control]]` on a channel | 32 |
| `[[seat]]` | **1** |
| `[[passenger_seat]]` | 32 |
| `[[hitch]]`, `[[engine]]`, `[[pump]]`, `[[container]]`, `[[tailgate]]` | 1 of each (X) |
| `[[body]]` | 33 (D) |
| `[[jaw]]` | 1 (X) |

**Space:** coordinates stay within ±20 m. A shape more than 100 m from its body's origin is refused (X). The mesh file is at most 16 MiB.

## Wheels, rig and mesh

- Wheels are numbered by `[[axle]]` order, **right (−x) wheel first**. `rig.toml` maps a mesh part to each wheel with `[[road_wheel]] part = "...", wheel = n`. An unmapped wheel is invisible, which is how a hidden outrigger wheel works.
- A wheel part's pivot must equal the physical hub. The geometry may sit off it along the axle.
- Mesh pipeline: model in Blender, export an OBJ in game axes (+x left, +y up, +z forward; Blender export with `forward_axis="NEGATIVE_Z", up_axis="Y"`), convert to `.mesh`, then validate.
- `[model] axes` may instead name the model's +x/+y/+z as forward, back, left, right, up or down, as a right-handed turn (X).
- Body shapes: `box`, `profile` (up to 17 [height, depth] points, extruded along x), and `hopper`. `hull = true` makes the body rest on soil as a solid (G).

## Two-wheelers

Stock `dirtbike.toml` and `snowmobile.toml` are dedicated tables driven by the game's own balance and rider code; a mod item cannot use them (S, G). A mod bicycle must stand on hidden outrigger wheels (a track ≥0.21 with one wheel of each axle drawn), so it rides like a narrow quad.

## Placement limits of mod items (G)

- A mod item appears on the station as a vehicle, a trailer, or a `[hooks]` attachment (which needs `bar`). Site recipes and the editor cannot place mod items.
- **One of each mod item per site.** Ship repeated pieces under different ids.
- Water-passing pipes are hard-coded to stock `pipe` / `pipe_small`.
- `[[recovery]] drawn = false` hides the ring, but chains still hook to it.

## Trailers: `[tow_eye]` (G)

**`[drawbar]` was removed in 8bc760ee0dcf.** Old trailer mods are refused ("[drawbar] was replaced by [tow_eye]") until they are converted.

A trailer:
- has no `[[seat]]`, because the tow vehicle simulates it while coupled;
- has no `[[track_pair]]`;
- stands on **one axle line**: one `[[axle]]` or a `[[bogie]]` of two, with no oscillating or strut mount;
- has its frame origin on the ground under the middle of that line, with hubs at tyre radius within 1 mm, and the eye ahead of it (its `z` over 0, D);
- puts `brake_torque` in `[wheels]`.

The eye height must suit the tow vehicle's pin (X):
- the **truck's pin is at 0.57 m**;
- the **hauler's and large loader's pins are at 1.0 m**;
- otherwise the game reports "hitch eye too high/low for the pin".

Stock machines with a pin (`[tow]` in their files): truck, hauler, large_loader, dozer, compactor, bandvagn.

Tested template (loads and is listed "as a trailer"):

```toml
[tow_eye]
eye = [0, 0.6, 12.82]   # ahead of the axle line, at the tow pin's height
reach = 0.5             # 0.01..2
reach_y = 0.3           # 0.01..2
draw_rate = 0.5         # 0.01..5
yaw_max_deg = 80        # 1..89
pitch_max_deg = 15
roll_max_deg = 10
like = "trailer"        # trailer, bale_trailer, forward_station, wheeled_crusher, screener
jack = "jack_slide"     # optional: names the jack's SLIDER JOINT, not its body

[[body]]                # the jack's foot
name = "jack"
mass = 50
center_of_mass = [0, 0.3, 10.53]
shape = [{ box = [0.7, 0.05, 0.2], at = [0, 0.05, 10.53] }]

[[joint]]
name = "jack_slide"
kind = "slider"
parent = "frame"        # the root, which the eye is on
child = "jack"
at = [0, 0.5, 10.53]
axis = [0, -1, 0]       # must point straight down
min = 0                 # 0 = wound up
max = 0.5               # travel down, in metres

[[ram]]
name = "jack_ram"
joint = "jack_slide"
pump = "hand"           # hand: a screw on a closed column. No force, valve, float or brake.
ask = "jack.value"
rate = 0.1              # required for a hand ram on a slider, in m/s (rate_deg on a hinge or a gimbal axis)

[[control]]
name = "jack"
kind = "axis"
label = "Jack"
ends = ["up", "down"]

[[panel]]               # where a player on foot works the trailer
name = "jack_panel"
body = "frame"
at = [-1.3, 1.0, 10.2]
controls = ["jack"]     # the walker's jack keys work one held control per panel for now

[wheels]
# … tyres as usual, plus:
brake_torque = 20000    # 1..1e6
```

Other trailer rules (X):
- `pump = "outlets"` feeds **one** ram (hinge or slider) from the tow vehicle's rear outlets, worked by its driver's lever. An outlets ram states no `ask`, and it needs `[tow_eye]`.
- `[[panel]]` fields: name, at, body, reach, reach_up, controls, lead. A towed item's controls work **only** from its panels.
- `[[value]]` rows add `needs` / `prompts` conditions (`<unit>.<output>` or `not <unit>.<output>`) that say what a walker may work at a panel and what the caption shows.
- A tow vehicle's `[[hitch]]` sets name, body, at, ask_reach, keep_reach, couple, brake, unseated (`"whole"` or `"brake"`), outlet and `takes` (kinds). It gets **one hitch**, needs a seat, and has no `[coupler]` beside it.
- Stock reference: `tipping_trailer.toml` has a 1300 kg frame, a 700 kg bed that tips 50° at 3.5°/s with 250 kN·m, and a six-stage ram.

## Conveyors and plants (ranges measured in game)

**Status:** a towed conveyor of our own loads, draws, is sold at the station, and its panel switch works (G). Its belt has not been seen moving: the parked machine sleeps, and a sleeping machine runs no script (G).

| row | fields: range | required | most per machine |
|---|---|---|---|
| `[[belt]]` | speed 0.1..10 · area 0.001..2 · rider_lift 0..0.5 · drop 0..5 · hood { front, foot } −5..5 | name, body, loop, speed, area, hood | 2 |
| `[[intake]]` | rate 1..5000 · take_depth 0.01..40 · half (3 numbers) 0.01..20 | name, body, at, half, rate, onto | 4 |
| `[[shaker]]` | rim 0..40 · hop_mps 0..10 · hop_s 0.02..10 · hop_spin 0..20 · hop_in 0..2 · half 0.05..20 | name, body, at, half, rim, hop_mps, hop_s | 4 |
| `[[jaw]]` | reach, lift 0..5 · chamber 0..20 · fit [least, middle] 0.01..20 · whole_m3 0.001..100 · break_s 0.01..60 · rate_lps 1..5000 · yield 0.1..10 · half [x, z] 0.05..10 · break_lift 0..5 · break_throw 0..1 · draw { stroke_s 0.01..10, parts 2..6, least_m3 0..100 } | name, body, onto, at, half, reach, lift, fit, whole_m3, yield | 1 |
| `[[panel]]` | reach 0.3..5 · reach_up 0.5..5 · at ±20 | name, body, at, controls | 4 |

Rules (G):
- Belt, intake, shaker and jaw need a `[scripts] step`. Nothing else runs them.
- An item with `[hooks]` cannot carry them. A trailer can.
- An intake and a jaw name a `[[belt]]` in `onto`.
- Two rows of different kinds cannot share a name.
- **A machine has 32 state slots.** A joint axis, an oscillating axle, a `[[road_drive]]` and a `[[value]]` use 1 each; an articulation and a `[[bogie]]` use 2.
- A belt needs `[model] rig = "rig.toml"` with a loop, and a mesh where every slat is a part of its own.

The item rows of our conveyor:

```toml
[[belt]]
name = "main"
body = "frame"
loop = "main"            # [loop.main] in rig.toml
speed = 2.0              # m/s
area = 0.05              # m² of material on the belt
hood = { front = 0.25, foot = 0.10 }
drop = 0.3
```

And an excerpt of its real rig, `[loop.main]` cut short with `…` (90 slats, so 90 `[[main_segment]]` rows and 10 supports):

```toml
[loop.main]
parts = ["frame"]
axis_x = [1, 0, 0]
axis_y = [0, 1, 0]
axis_z = [0, 0, 1]
points = [[5.05254, 1.16168, 0], [3.71921, 1.59501, 0], …]   # [z, y, part index], all round the loop, carrying run first
length = 17.88508
segments = 90
thickness = 0.024
width = 0.6

[[main_segment]]
node = "belt_000"
index = 0

[[main_support]]
z = 5.0
y = 1.0
r = 0.17
kind = "plain"           # plain, idler, return, bend or drive
part = 0                 # the head pulley's support is the "drive"

[[main_pulley]]
node = "head_pulley"
radius_m = 0.17
```
