#!/usr/bin/env python3
"""Checks a Dirt Town map (site) without starting the game.

usage: py check_site.py <site folder or .toml> [...]

ERROR  the game skips the row, or the whole map does not show or load
warn   a known trap, or a name we do not know (it may still be right)

The rules come from the game's own messages (build 0.2.0 8bc760ee0dcf) and from published maps.
A clean report does not prove a map is good: play it, and search dirttown.log for "skipped".
"""
import os, re, sys, json, glob, struct, zlib, difflib, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    _k = json.load(open(os.path.join(HERE, "site_keys.json"), encoding="utf-8"))
    FIELDS, ALWAYS, POOL = _k["fields"], _k["always"], set(_k["pool"])
except (OSError, ValueError, KeyError):
    FIELDS, ALWAYS, POOL = {}, {}, set()

MATERIALS = set("sand gravel clay asphalt ice snow rock concrete duff topsoil moraine dirt quartz quartz_gravel rusty_ore "
                "blue_ore_2 rusty_ore_2".split())
ALIASES = set("tilled rubble timber walk roadmix chert paint_rock blackjack space_rock space_gravel blue_ore blue_ore_3".split())
MACHINES = set("dozer excavator large_loader compactor truck hauler hooklift dirtbike feeder bandvagn snowmobile tractor".split())
GONE_MACHINES = {"medium_loader": "large_loader"}
# classes the program knows but the game does not ship: the log says "not in this build; left out" (seen for the tractor)
UNSHIPPED = {"tractor", "bandvagn", "snowmobile"}
# wrong fields with a message of their own
SAID_BELOW = {("ride_key_add", "say"), ("ride_key_set", "say"), ("mission_set", "name")}
ATTACHMENTS = set("tipper bucket planing_bucket large_bucket rock_bucket tiltrotator breaker rock_claw wheeled_crusher screener "
                  "forks forward_station pipe pipe_small flatrack".split())
PROPS = {"marker_post", "sign"}
PLANTS = set("grass hay heath ditch scrub lawn flowers".split()) | {"", "none"}
TREES = {"pine", "birch", "oak"}
TRACKS = set("Red Blue Yellow Green Black Purple Pink Cyan".split())
SOFT = set("sand gravel clay dirt topsoil duff snow".split())
DEAD_TOOLS = set("stones prop_line node_pole building_add building_set building_delete findings".split())
KINDS = set("reach level fill jump find rock clear stones strip island sold crush blast track laps drop todo pile blown gap "
            "drain rescue cover scrub".split())
RECT = set("level fill rock clear stones strip pile blown gap drain rescue cover scrub".split())
SHARE = set("level strip blown pile cover scrub clear drain".split())
NEEDS_MATERIAL = set("fill strip blown pile cover sold blast".split())
NEEDS_MACHINE = set("reach find jump gap rescue".split())
SITE_SET = set("weather layers field water bedding shore rim stands rocks water_bake byline floor open_edge settle drive".split())
ON_ROAD = set("road_set road_delete road_give_way road_markings road_wear_set node_move node_extend node_insert node_delete "
              "node_join node_lift node_grade node_tangent".split())


def is_num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
def hint(word, known):
    near = [] if isinstance(word, str) and word in known else difflib.get_close_matches(str(word), [str(k) for k in known], 1, 0.7)
    return ": did you mean '%s'?" % near[0] if near else ""


class Report:
    def __init__(self, path): self.path, self.errors, self.warnings = path, [], []
    def err(self, m): self.errors.append(m)
    def warn(self, m): self.warnings.append(m)


def png_info(path):
    """(width, height, bits, colour type) of a PNG, or None."""
    with open(path, "rb") as f:
        b = f.read(26)
    return struct.unpack(">IIBB", b[16:26]) if len(b) == 26 and b[:8] == b"\x89PNG\r\n\x1a\n" else None


def check_site_table(rep, t):
    s = t.get("site")
    if not isinstance(s, dict):
        rep.err("no [site] table"); return None
    cells = s.get("cells", 1024); cells = cells if isinstance(cells, list) else [cells, cells]
    size = s.get("cell_size", 0.25)
    if len(cells) != 2 or not all(isinstance(c, int) and c > 0 for c in cells) or not is_num(size) or size <= 0:
        rep.err("[site] cells is one or two whole numbers, and cell_size a number over 0"); return None
    if any(c % 32 for c in cells):
        rep.err("[site] cells is %d by %d, which is not a multiple of 32 on both sides" % tuple(cells))
    o = s.get("origin", [0, 0])
    if not (isinstance(o, list) and len(o) == 2 and all(is_num(v) for v in o)):
        rep.err("[site] origin is not two numbers, x and z in cells"); o = [0, 0]
    elif any(v % 32 for v in o):
        rep.err("[site] origin is not a multiple of 32 on both axes")
    if "drive" in s and s["drive"] not in ("right", "left"):
        rep.err("[site] drive is '%s', which is not right or left" % s["drive"])
    layers = s.get("layers")
    if isinstance(layers, list):
        for i, l in enumerate(layers):
            if not isinstance(l, dict) or "material" not in l:
                rep.err("[site] layers[%d] has no material" % i)
            elif not isinstance(l["material"], str) or l["material"] not in MATERIALS | ALIASES:
                rep.err("[site] layers[%d]: no material called '%s'%s" % (i, l["material"], hint(l["material"], MATERIALS)))
    if "materials" in s:
        m = s["materials"]
        if not isinstance(m, list): rep.err("[site] materials is not an array of material names")
        elif not m: rep.err("[site] materials is empty: name the site's materials or leave the key out")
    x0, z0 = o[0] * size, o[1] * size
    return x0, z0, x0 + cells[0] * size, z0 + cells[1] * size


def check_task(rep, where, r, seated, materials):
    kind = r.get("kind")
    if kind not in KINDS:
        rep.err("%s: kind = '%s' is no task kind%s" % (where, kind, hint(kind, KINDS))); return
    if not r.get("name"):
        rep.err("%s has no name: the mission window reads it" % where)
    num = lambda k, d: r[k] if is_num(r.get(k)) else d
    if kind in RECT and not (num("sx", 0) > 0 and num("sz", 0) > 0):
        rep.err("%s is a %s task: its rect's sides, sx and sz, must both be over 0" % (where, kind))
    if kind in SHARE and not 0 < num("share", 0.5) <= 1:
        rep.err("%s has share = %g: it is over 0 and at most 1" % (where, r["share"]))
    for k, low, open_end in (("tonnes", 0, True), ("count", 1, False), ("depth", 0, True), ("tolerance", 0, False), ("half_min", 0, False),
                             ("length", 0, kind == "track"), ("width", 0, False), ("step", 0, True), ("radius", 0, True)):
        if is_num(r.get(k)) and (r[k] <= low if open_end else r[k] < low):
            rep.err("%s has %s = %g: it must be %s %g" % (where, k, r[k], "over" if open_end else "at least", low))
    if kind in ("fill", "sold", "crush") and "tonnes" not in r:
        rep.err("%s is a %s task with no tonnes" % (where, kind))
    if kind == "drop" and not num("height", 0) > 0:
        rep.err("%s is a drop task: height, the fall in metres, must be over 0" % where)
    if kind == "pile" and is_num(r.get("height")) and is_num(r.get("to")) and r["to"] < r["height"]:
        rep.err("%s: the last stage, to, is lower than the first, height" % where)
    if kind == "pile" and num("spoiled", 0.25) >= num("purity", 1):
        rep.err("%s: spoiled must be under purity" % where)
    if kind == "level" and "height" not in r:
        rep.warn("%s is a level task with no height: state it in world metres" % where)
    if kind in NEEDS_MATERIAL and not r.get("material"):
        rep.err("%s is a %s task with no material" % (where, kind))
    for m in [r.get("material")] + (r["also"] if isinstance(r.get("also"), list) else []):
        if m and m not in materials:
            rep.err("%s: material '%s' is not in this site's table%s" % (where, m, hint(m, materials)))
    if kind == "blast" and r.get("material") in SOFT:
        rep.err("%s: no shot breaks %s into pieces: name a stone, such as rock" % (where, r["material"]))
    if kind == "laps" and r.get("track") and r["track"] not in TRACKS:
        rep.err("%s: track = '%s' is no track's colour: %s" % (where, r["track"], ", ".join(sorted(TRACKS))))
    if "water_reach" in r and kind not in ("cover", "scrub", "clear"):
        rep.err("%s: only a cover, scrub or clear task takes water_reach" % where)
    if r.get("protected_stones") and kind == "clear" and not r.get("stones"):
        rep.err("%s: protected_stones without stones = true" % where)
    m = r.get("machine")
    if kind in NEEDS_MACHINE and not m:
        rep.err("%s is a %s task with no machine" % (where, kind))
    if m:
        base = re.sub(r"_\d+$", "", str(m))
        if seated.get(base, 0) == 0:
            rep.err("%s: machine = '%s', which this site does not seat: it needs a machine row%s" % (where, m, hint(base, MACHINES)))
        elif m != base and int(m.rsplit("_", 1)[1]) > seated[base]:
            rep.err("%s: machine = '%s', but the site seats %d %s" % (where, m, seated[base], base))


ONE_WORD = ("kind", "name", "id", "mission", "material", "track", "machine", "species")     # never a list in the 42,744 rows we know


def tidy(rep, rows, lines):
    """Say which one-word fields are lists or tables, and return rows where they are text, so every check can look them up."""
    odd, out = lambda v: isinstance(v, (list, dict)), []
    for i, r in enumerate(rows):
        if isinstance(r, dict):
            r = dict(r); where = "%s (%s)" % ("line %d" % lines[i] if lines else "row %d" % i, r.get("tool"))
            for k in ONE_WORD:
                if odd(r.get(k)):
                    r[k] = str(r[k]); rep.err("%s: %s must be one word or number, not a list or a table" % (where, k))
            for k in ("also", "kinds"):
                if isinstance(r.get(k), list) and any(odd(v) for v in r[k]):
                    r[k] = [str(v) if odd(v) else v for v in r[k]]; rep.err("%s: %s must be a list of words" % (where, k))
        out.append(r)
    return out


def check_recipe(rep, t, folder, bounds, lines):
    rows = t.get("recipe")
    if rows is None:
        return
    if not isinstance(rows, list):
        rep.err("recipe is not a list of rows"); return
    rows = tidy(rep, rows, lines)
    site = t.get("site") if isinstance(t.get("site"), dict) else {}
    materials = ({m for m in site["materials"] if isinstance(m, str)} if isinstance(site.get("materials"), list) and site["materials"] else MATERIALS) | ALIASES
    tables = lambda k: len(t[k]) if isinstance(t.get(k), list) else int(k in t)
    seated = {m: tables(m) for m in MACHINES | set(GONE_MACHINES)}
    # what stands on the map and can take a spawn row; the station and the player always can
    for r in rows:
        if isinstance(r, dict) and r.get("tool") == "machine" and r.get("name") in seated and r.get("disabled") is not True:
            seated[r["name"]] += 1
    placed = dict(seated); placed.update(avatar=1, forward_station=1)
    for r in rows:
        if isinstance(r, dict) and r.get("tool") == "attachment" and r.get("name") in ATTACHMENTS and r.get("disabled") is not True:
            placed[r["name"]] = placed.get(r["name"], 0) + 1
    missions = t.get("mission") if isinstance(t.get("mission"), list) else [t["mission"]] if isinstance(t.get("mission"), dict) else []
    tasks_of = {i: len(m.get("task", [])) for i, m in enumerate(missions) if isinstance(m, dict)}
    next_task = sum(tasks_of.values()); task_ids = {"task:%d" % i for i in range(next_task)}
    for r in rows:      # a site_rect row moves the map's edges
        if isinstance(r, dict) and r.get("tool") == "site_rect" and isinstance(r.get("rect"), list) and len(r["rect"]) == 4:
            bounds = r["rect"]
    blocked = {}
    roads, starts, again, heightmaps, unknown = set(), {}, {}, [], {}
    for i, r in enumerate(rows):
        tool = r.get("tool") if isinstance(r, dict) else None
        where = "%s (%s%s)" % ("line %d" % lines[i] if lines else "row %d" % i, tool, " " + str(r["id"]) if tool and "id" in r else "")
        if not isinstance(tool, str):
            rep.err("row %d has no tool" % i); continue
        if tool in DEAD_TOOLS:
            rep.warn("%s: this tool does nothing any more" % where); continue
        if FIELDS and tool not in FIELDS:
            rep.err("%s: names no tool, so the game drops the row%s" % (where, hint(tool, FIELDS))); continue
        off = r.get("disabled") is True
        # fields
        for k in r:
            if FIELDS and k not in FIELDS[tool] and (tool, k) not in SAID_BELOW and k not in ("tool", "group", "disabled", "id"):
                key = (tool, k)
                unknown.setdefault(key, [where, 0])[1] += 1
        for k in ALWAYS.get(tool, ()):
            if k not in r and not off:
                rep.warn("%s has no %s: every such row we know states it" % (where, k))
        if off:
            continue
        # names of materials, plants, trees
        for k in ("material", "rock_material"):
            m = r.get(k)
            if isinstance(m, str) and m and tool not in ("task_add", "task_set") and m not in materials:
                rep.err("%s: no material called '%s'%s" % (where, m, hint(m, materials)))
        for m in r.get("materials", []) if isinstance(r.get("materials"), list) else []:
            if isinstance(m, str) and m and m not in materials:
                rep.err("%s: no material called '%s'%s" % (where, m, hint(m, materials)))
        known = PLANTS if tool.startswith("vegetation") else TREES if tool.startswith("tree") else None
        for k in (r.get("kinds") if isinstance(r.get("kinds"), list) else []) + ([r["species"]] if "species" in r else []):
            if known and k not in known:
                rep.warn("%s: '%s' is no plant or tree we know%s" % (where, k, hint(k, known)))
        # places
        if bounds and tool in ("machine", "spawn", "attachment", "prop", "task_add", "pond", "heightmap", "cover"):
            at = r["at"] if isinstance(r.get("at"), list) and len(r["at"]) == 2 else [r.get("x"), r.get("z")]
            if all(is_num(v) for v in at) and not (bounds[0] <= at[0] <= bounds[2] and bounds[1] <= at[1] <= bounds[3]):
                rep.warn("%s stands at (%g, %g), off the map (%g to %g, %g to %g)" % ((where,) + tuple(at) + (bounds[0], bounds[2], bounds[1], bounds[3])))
        for k in ("radius", "sx", "sz", "width"):
            if is_num(r.get(k)) and r[k] < 0:
                rep.warn("%s has %s = %g" % (where, k, r[k]))
        # files
        if isinstance(r.get("file"), str) and tool in ("heightmap", "cover", "vegetation_cover"):
            p = os.path.join(folder, r["file"])
            if not os.path.isfile(p):
                rep.err("%s: file '%s' is not beside the map" % (where, r["file"]))
            else:
                info = png_info(p)
                if not info:
                    rep.warn("%s: '%s' is not a PNG" % (where, r["file"]))
                elif tool == "heightmap":
                    heightmaps.append((where, r, info))
        elif tool in ("heightmap", "cover") and not r.get("file") and "materials" not in r:
            rep.warn("%s names no file" % where)
        if tool == "cover" and isinstance(r.get("materials"), list):
            for k in ("thicknesses", "densities"):
                if isinstance(r.get(k), list) and len(r[k]) != len(r["materials"]):
                    rep.warn("%s has %d materials and %d %s" % (where, len(r["materials"]), len(r[k]), k))
            th = r.get("thicknesses")
            if isinstance(th, list) and len({v for v in th if is_num(v) and v > 0}) > 1:
                rep.warn("%s: different thicknesses make steps at the material borders; use one for all" % where)
        if tool == "forest_floor" and is_num(r.get("rise_height")) and r["rise_height"] > 1:
            rep.warn("%s: rise_height %g puts brown rings around the clumps; about 0.5 looks right" % (where, r["rise_height"]))
        if tool == "race_track":
            if r.get("kind") not in TRACKS:
                rep.err("%s: '%s' names no track colour: %s" % (where, r.get("kind"), ", ".join(sorted(TRACKS))))
            elif isinstance(r.get("points"), list) and len(r["points"]) % 2:
                rep.err("%s has an odd number of points: a gate is two" % where)
        if tool == "prop" and r.get("name") not in PROPS:
            rep.err("%s: no prop called '%s': %s" % (where, r.get("name"), ", ".join(sorted(PROPS))))
        # machines
        if tool == "machine":
            n = r.get("name")
            if n in GONE_MACHINES:
                rep.warn("%s: the game no longer has a %s; use %s" % (where, n, GONE_MACHINES[n]))
            elif n not in MACHINES:
                rep.err("%s: no machine class called '%s'%s" % (where, n, hint(n, MACHINES) or (
                    ": it is an attachment row's" if n in ATTACHMENTS else ": a mod item cannot be placed by a map, it is bought at the station")))
            if n in UNSHIPPED:
                (rep.err if n == "tractor" else rep.warn)("%s: the shipped game has no %s and leaves it out" % (where, n))
            if "pose" in r and n == "excavator" and not (isinstance(r["pose"], list) and len(r["pose"]) == 5):
                rep.err("%s: an excavator's pose is 5 numbers: slew, boom, stick, bucket, thumb" % where)
        if tool == "attachment":
            n = r.get("name")
            if n not in ATTACHMENTS:
                rep.err("%s: no attachment kind called '%s'%s" % (where, n, hint(n, ATTACHMENTS)))
        if tool in ("spawn", "spawn_delete"):
            n = str(r.get("machine")); base = re.sub(r"_\d+$", "", n); nth = int(n[len(base) + 1:]) if n != base else 1
            if tool == "spawn" and placed.get(base, 0) < nth:
                if base in MACHINES | ATTACHMENTS:
                    why = ": it needs %s row with name = '%s' too" % ("a machine" if base in MACHINES else "an attachment", base)
                else:
                    why = hint(base, MACHINES | ATTACHMENTS)
                rep.err("%s: no machine called '%s' on this site%s" % (where, n, why))
            if tool == "spawn" and base != "avatar" and all(is_num(r.get(k)) for k in "xz"):
                first = starts.setdefault(n, (where, r["x"], r["z"]))
                if abs(first[1] - r["x"]) + abs(first[2] - r["z"]) > 1:
                    again[base] = again.get(base, max(placed.get(base, 0), 1)) + 1
                    rep.warn("%s names the same %s as %s, so it moves that one. For one more, add a machine row and call it '%s_%d'" % (
                        where, n, first[0].split(" (")[0], base, again[base]))
            if "own" in r:
                if r["own"] not in ("owned", "world"):
                    rep.err("%s: own = '%s' is neither owned nor world" % (where, r["own"]))
            if "forward_station" in r:
                if r["forward_station"] not in ("hitched", "none"):
                    rep.err("%s: forward_station = '%s' is neither hitched nor none" % (where, r["forward_station"]))
                elif base != "truck":
                    rep.err("%s: '%s' is no truck and hitches no forward station" % (where, n))
            if "carried" in r:
                if r["carried"] not in ("flatrack", "tipper", "none"):
                    rep.err("%s: carried = '%s' is none of flatrack, tipper and none" % (where, r["carried"]))
                elif base != "hooklift":
                    rep.err("%s: '%s' is no hooklift and carries no container" % (where, n))
            if "attachment" in r and base not in ("large_loader", "excavator"):
                rep.err("%s: '%s' is no wheel loader or excavator and starts with no attachment" % (where, n))
        # site settings
        if tool == "site_set":
            k = r.get("kind")
            if k not in SITE_SET:
                rep.warn("%s: kind = '%s' is no setting we know%s" % (where, k, hint(k, SITE_SET)))
            if "season" in r and r["season"] not in ("summer", "fall", "winter", "spring"):
                rep.err("%s: season is '%s', which is not summer, fall, winter or spring" % (where, r["season"]))
            if is_num(r.get("wetness")) and not 0 <= r["wetness"] <= 1:
                rep.err("%s: wetness is outside 0 to 1" % where)
            if is_num(r.get("hour")) and not 0 <= r["hour"] <= 24:
                rep.err("%s: the hour is outside 0 to 24" % where)
        # roads
        if tool in ("road", "lot"):
            roads.add(r.get("id"))
            n = len(r["points"]) if isinstance(r.get("points"), list) else 0
            if n < (2 if tool == "road" else 3):
                rep.err("%s has %d points: a %s wants at least %d" % (where, n, tool, 2 if tool == "road" else 3))
        if tool in ON_ROAD and "id" in r and r["id"] not in roads:
            rep.err("%s: no road called '%s' before this row%s" % (where, r["id"], hint(r["id"], roads)))
        # missions
        if tool == "task_add":
            m = r.get("mission", 0)
            if r.get("id") != "task:%d" % next_task:
                rep.err("%s: the next task is task:%d, not '%s'" % (where, next_task, r.get("id"))); continue
            next_task += 1
            if m in blocked:
                rep.err("%s: skipped too, because %s was refused in the same mission" % (where, blocked[m])); continue
            before = len(rep.errors); check_task(rep, where, r, seated, materials)
            if len(rep.errors) > before:
                blocked[m] = r["id"]; continue
            tasks_of[m] = tasks_of.get(m, 0) + 1; task_ids.add(r["id"])
        if tool in ("task_set", "task_move", "task_delete") and r.get("id") not in task_ids:
            rep.err("%s: no task called '%s' before this row" % (where, r.get("id")))
        if tool.startswith("ride_key") or tool in ("mission_set", "mission_delete"):
            m = r.get("mission", 0)
            if not tasks_of:
                rep.err("%s: the site has no mission yet: put it after the first task_add" % where)
            elif m not in tasks_of:
                rep.err("%s: no mission %s yet: put it after that mission's first task_add" % (where, m))
            elif m and (tool.startswith("ride_key") or r.get("kind") == "road"):
                rep.err("%s: the ride and the road goal are mission 0's" % where)
            if tool.startswith("mission_") and r.get("kind") not in ("mission", "road"):
                rep.err("%s: kind = '%s' is not mission or road" % (where, r.get("kind")))
            if tool == "mission_set" and r.get("name") and not r.get("title"):
                rep.warn("%s: the game reads a mission's name from 'title', not 'name'" % where)
        if tool in ("ride_key_add", "ride_key_set"):
            if is_num(r.get("ride_tick")) and r["ride_tick"] < 0:
                rep.err("%s: a ride's ticks count from its start" % where)
            if "pos" in r and r.get("pos") == r.get("look"):
                rep.err("%s: a ride key looks at its own pos" % where)
            if r.get("say") and not r.get("text"):
                rep.warn("%s: the game reads a ride's line from 'text', not 'say': the words will not show" % where)
            if tool == "ride_key_add" and "pos" not in r and not r.get("text"):
                rep.err("%s: a ride key needs a view or a line" % where)
    for (tool, k), (where, n) in unknown.items():
        rep.warn("%s has a field '%s' that tool is not known to take%s%s" % (where, k, hint(k, FIELDS[tool]), " (%d rows)" % n if n > 1 else ""))
    if len(heightmaps) == 1:
        where, r, info = heightmaps[0]
        step = abs(r.get("high", 0) - r.get("low", 0)) / 255 if is_num(r.get("high")) and is_num(r.get("low")) else 0
        if info[2] <= 8 and step > 0.05:
            rep.warn("%s: an 8-bit heightmap over %g m makes %.2f m terraces: use a 16-bit PNG" % (where, step * 255, step))


def check_site(path):
    """path: the site's folder or its .toml. Returns a Report."""
    path = os.path.abspath(path); rep = Report(path)
    if os.path.isdir(path):
        folder, name = path, os.path.basename(path); f = os.path.join(folder, name + ".toml")
        if not os.path.isfile(f):
            rest = [os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(folder), "*.toml")) if not p.endswith("workshop.toml")]
            rep.err("no %s.toml in the folder: the file and its folder must share one name, or the map does not show%s" % (
                name, " (found %s)" % ", ".join(rest) if rest else "")); return rep
    else:
        f, folder = path, os.path.dirname(path)
    raw = open(f, "rb").read()
    try:
        t = tomllib.loads(raw.decode("utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        rep.err("does not parse as TOML: %s" % e); return rep
    if not t.get("name"):
        rep.warn("no name: the menu shows 'unnamed'")
    bounds = check_site_table(rep, t)
    at = [n for n, l in enumerate(raw.decode("utf-8-sig").splitlines(), 1) if re.match(r"\s*(recipe\s*=\s*\[)?\s*\{\s*tool\s*=", l)]
    check_recipe(rep, t, folder, bounds, at if isinstance(t.get("recipe"), list) and len(at) == len(t["recipe"]) else None)
    packed = len(zlib.compress(raw, 6)) / 1e6
    if packed > 16:
        rep.warn("the site file packs to about %.1f MB: the limit is 16 MB" % packed)
    return rep


def main(args):
    if not args:
        print(__doc__); return 2
    bad = 0
    for a in args:
        rep = check_site(a); bad += bool(rep.errors)
        print("%s: %d errors, %d warnings" % (os.path.basename(rep.path), len(rep.errors), len(rep.warnings)))
        for level, ms in (("ERROR", rep.errors), ("warn ", rep.warnings)):
            alike = {}
            for m in ms:       # the same words with other numbers: say it five times, then count
                k = re.sub(r"[-\d.]+", "#", m); alike[k] = alike.get(k, 0) + 1
                if alike[k] <= 5: print("  %s %s" % (level, m))
            for k, n in alike.items():
                if n > 5: print("  %s ... and %d more like: %s" % (level, n - 5, k[:110]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
