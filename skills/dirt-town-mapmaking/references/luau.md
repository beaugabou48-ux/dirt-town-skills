# Luau scripts in mod items

Evidence:
- **G** = seen working in game.
- **X** = read from the game's own messages, so test it with a small mod before relying on it.

Build 0.2.0 (8bc760ee0dcf), 22 Dec 2026.

## Files

`[scripts]` in the item TOML names up to three `.luau` files in the mod folder:

| file | functions | runs |
|---|---|---|
| `step` | `step(dt)`, optional `start(how)` | on the game that simulates the machine (G) |
| `render` | `render(dt)` | on every game that shows the machine (X) |
| `cab` | `cab(dt, fresh)` | when the eye is in the cab; needs a seat (X) |

- `[tune]` in the item holds named numbers, read as `tune.<name>` (X).
- A script that fails or throws is stopped, and the machine goes on without it (X). Read `dirttown.log`.
- Libraries: coroutine, table, string, math, utf8, bit32, buffer, vector and `print`. There is no file access (X).

**A parked machine sleeps, and `step` then stops running (G).** The log's `machine cost` line shows each machine's `awake %`. In our test a panel switch was set to on while the machine slept, and the belt still did not run.

## A switch that runs a belt

The item loads, the switch shows on foot, and the log records it (G). The belt has **not** been seen moving yet, because the machine slept.

```luau
local belt = nil
function start(how)
  belt = machine.belt("main")
end
function step(dt)
  if belt == nil then belt = machine.belt("main") end
  if machine.lever("run") > 0.5 then belt:run(1) else belt:run(0) end
end
```

```toml
[scripts]
step = "step.luau"

[[control]]
name = "run"
kind = "toggle"
label = "Belt"

[[panel]]
name = "belt_panel"
body = "frame"
at = [-0.75, 1.0, 4.10]
controls = ["run"]
```

## The machine table (X unless marked)

| group | calls |
|---|---|
| state | `machine.running`, `machine.time`, `machine.occupied`, `machine.stalled`, `machine.towing`, `machine.coupled` |
| drive | `machine.throttle`, `machine.braking`, `machine.forward_speed`, `machine.track_speed`, `machine.brake_share`, `machine.pump_load`, `machine.drive_load` |
| joints | `machine.joint`, `machine.joint_speed`, `machine.joint_range`, `machine.joint_load`, `machine.axis("<joint>.<axis>")` |
| controls | `machine.lever(name)` (G for a panel toggle), `machine.pressed(name)` (a control of kind "press", in step only), `machine.worked(name)`, `machine.latch`, `machine.release` |
| objects | `machine.belt(name)` (G: loads), `machine.ram(name)`, `machine.intake`, `machine.shaker`, `machine.value`, `machine.grade`, `machine.part`, `machine.voice`, `machine.hands` |
| world | `machine.impacts`, `machine.contacts`, `machine.chains`, `machine.chain_pull` |
| player | `machine.toast(text)`: one line; a second one within a few seconds is dropped |

- `machine.latch` works only in `step` or `start`, and only on a toggle.
- `machine.release` lets go a **panel's** toggle; a seat's toggle is held by the driver's key.

## Objects (X)

| object | methods | rules |
|---|---|---|
| Ram | `Ram:ask(share)`, `Ram:command`, `Ram:float`, `stroke`, `rate` | `ask` needs a pump and comes before `command` in the same step |
| Belt, Intake, Shaker, Jaw | `Belt:run(share)`, `Intake:run`, `Shaker:run`, `Jaw:run` | step only. Nothing else moves them. A belt's share is 0..1 |
| Value | `Value:set` | step or start only |
| Body | `Body:velocity`, `Body:position`, `Body:height`, `Body:touching`, `Body:contacts`, `Body:asleep`, `Body:bears`, `Body:carry` | |
| Part | `Part:turn`, `Part:spin`, `Part:slide`, `Part:roll` | render or cab only. A part that a body or wiper already moves is refused |
| Voice | `Voice:load` ([[engine_voice]]), `Voice:hit`, `Voice:land`, `Voice:wiggle` ([[klonk]]), `Voice:play` ([[loop_voice]]) | render only |
| Hands | `lever`, `travel`, `brake`, `range` | cab only; ask again every tick |

A value past its cap is clamped, and a value that is not a finite number is refused. The log says each once.
