# Work in phases, and criticise each one

A map or a mod made in one go hides its faults until the end. Work in short phases, each with one goal, and close each phase with an honest sheet. The sheet lives in a `PHASES.md` beside the project.

## The phases

| # | Mod | Map | It ends when |
|---|---|---|---|
| 0 | Brief: its job in the game, real photos, size, mass, limits | Brief: a real place, the player's work, size | The player agrees with the brief |
| 1 | Boxes and cylinders at true size, final part names, pivots, collision | Relief from a process, rough zones | It loads, and the scale is right beside a stock machine |
| 2 | Function: joints, rams, controls, scripts, hitch | Play: roads, slopes, spawns, station, missions | A list of tests, each passed in game |
| 3 | Shape and palette (about 60/30/10) | Natural shape: erosion, broken symmetry, soft edges | The silhouette is recognised at 30 m, or no shape could be drawn with a compass |
| 4 | Mechanical details, where the player looks | Materials and water | Nothing floats, nothing is collage-sharp |
| 5 | Wear: dark hollows, bright edges, dust from below | Life: plants, rocks, signs of use | It looks used, not new |
| 6 | Sounds, lamps, picture, one real job | One half hour of real play | The player says so |

Function comes before looks: no bolt before it drives. Number the remarks (C1, C2, …) and keep each one until it is done, or dropped with a reason.

## The sheet

`scripts/critique.py` writes the start of it, without the game:

```
python critique.py <mod or map folder> --phase 1 --append PHASES.md
```

It measures, points at what looks wrong, and asks what it cannot measure.

- **Mods:** size, triangles, colours by area, plain paint, left and right as exact mirrors, pieces that touch nothing, empty collision boxes, load on the tow eye.
- **Maps:** slopes, symmetry, level areas and paint patches that match a circle, an ellipse or a rectangle, rings of rocks, even spacing, machines parked on a slope, and tasks that are all "go there".
- **Both:** what the checkers report, and, from the second sheet on, each number beside its earlier value.

It gives no mark. A sheet with nothing flagged only means the tool saw nothing.

## Rules for an honest critique

1. **Every answer needs a proof**: a picture, a line of the log, a number. With no proof, write "not checked".
2. **Worst first.** A machine whose main job fails is not "almost done" because it looks good.
3. **Say where you were wrong**, what you took for granted, and what it cost. The next phase starts from that.
4. **Bet before you test.** Write what you expect, then look. Rules made to fit the mistakes you already saw always look perfect: our mod checker agreed with the game on every known case, and still got only about half of three new blind tests right.
5. **Test with mistakes you did not choose.** Break your own work at random and see what your checks miss.
6. **Look at it yourself.** Numbers find a ring of rocks. They don't tell you that a boom reads as a plank.
7. **End with one question for the player**, the one whose answer changes the next phase.
