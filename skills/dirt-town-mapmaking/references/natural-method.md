# Natural method (apply every time)

## Golden rule

Nothing symmetric, nothing geometric. If a shape can be drawn with a compass or ruler (circle, ellipse, rectangle, ring, straight line, regular arc), it will look fake, even with noise on top.

## Shapes come from a process, not a formula

- Relief: warped noise → erosion → talus and slumping.
- Pit: dig benches along the ore body. Carve the ramp *into* a wall, starting at the rim.
- Spoil dump: tipped from the end of a haul road, in lobes and steps that follow the slope.
- Road: pathfinding over the terrain, then smoothing.
- Pad: placed where the ground is flattest, with an outline that follows the contours.
- Lake: flood-fill below a sill, never a drawn oval.
- After any earthwork, run a light erosion and talus pass to age it, then finish only the functional surfaces.

## Start from the real world

1. Before designing, look at real references (aerial or satellite photos) of the same kind of place.
2. Note what makes them natural: asymmetry, outlines, transitions, what is broken, worn or overgrown.
3. Copy the process, not the silhouette.

## Placement cues

- **Materials:**
  - rock on steep slopes (above about 70 %);
  - gravel scree in hollows;
  - clay in wet flats;
  - dirt only on fresh cuts;
  - gravel on roads and pads;
  - topsoil elsewhere.
- **Trees:**
  - density from noise (stands and clearings), thinning with slope;
  - pine high or steep, birch in wet spots;
  - sparse clumps on bare rock slopes.
- **Boulders:** clusters of 1–4 at cliff feet and on scree, never spread evenly.
- **Forest roads:**
  - grade ≤10 % sustained, ≤15 % for short pitches;
  - curve radius ≥15 m (≥25 m for trucks);
  - hairpins flatter and wider;
  - streams crossed at right angles at the narrowest point.
  - The stock road tool aims for 6 % main and 8 % max ([stock data](stock-data.md#roads-s-roadstoml)).

## Work order

Macro relief → main erosion → plan zones and roads on the eroded terrain → rough shaping → light erosion and talus → finish the functional surfaces → materials → water → trees and rocks → spawns and missions → checks → critical review.

Shaping before erosion ruins roads; erosion after shaping looks too fresh. Make one change at a time and show it early.

## Critical review (before showing anything)

Look at the overview AND a close zoom, and answer honestly:

- Does any shape read as a circle, ellipse, rectangle, ring or straight line? → redo it.
- Is there symmetry (left-right, concentric, even spacing)? → break it.
- Are there identical repeated items (piles, trees, benches of equal width)? → vary size, shape and spacing.
- Are edges collage-sharp? → add a transition, scree or vegetation.
- Does an object sit *on* the terrain instead of being part of it? → redo it from the terrain.
- Would this image stand beside a real photo without shame? If not, it isn't finished.
- Ride the intro camera and watch for stripes, terraces and brown scars.

Tell the player what is still weak instead of hiding it.
