#!/usr/bin/env python3
"""Check a Dirt Town Workshop mod (format 2) before starting the game.

The game reads mods only at startup and refuses a mod at its FIRST error. This script lists
every error it can find at once, using rules measured in game (build 0.2.0 8bc760ee0dcf,
Steam branch staging3, Dec 2026). The game's log stays the final word.

Usage:
    python check_mod.py <mod folder> [<mod folder> ...]
    python check_mod.py --all <mods folder>      # every mod in a folder, e.g. %APPDATA%\\Dirt Town\\<id>\\mods

Needs Python 3.11 or newer (for tomllib). No other packages.
Exit code: 0 = no errors, 1 = errors found, 2 = bad usage.
"""
import os
import re
import sys
import wave

try:
    import tomllib
except ImportError:  # Python < 3.11
    print("check_mod.py needs Python 3.11 or newer (tomllib).", file=sys.stderr)
    sys.exit(2)

BUILD = "0.2.0 (8bc760ee0dcf), staging3"

# ---------------------------------------------------------------- rules measured in game
# (section, field): (low, high, whole_number). Bounds are inclusive unless noted in LOW_EXCLUSIVE.
RANGES = {
    ("wheels", "radius"): (0.05, 3, False), ("wheels", "width"): (0.05, 3, False),
    ("wheels", "mass"): (1, 10000, False),
    ("wheels", "suspension_min"): (0, 2, False), ("wheels", "suspension_max"): (0, 2, False),
    ("wheels", "suspension_freq"): (0.1, 20, False), ("wheels", "suspension_damping"): (0, 5, False),
    ("wheels", "tyre_freq"): (0.1, 20, False), ("wheels", "tyre_damping"): (0, 5, False),
    ("wheels", "ride_damping"): (0, 2, False), ("wheels", "rim_radius"): (0.01, 3, False),
    ("wheels", "friction"): (0.1, 3, False),
    ("wheels", "longitudinal_friction"): (0.1, 5, False), ("wheels", "lateral_friction"): (0.1, 5, False),
    ("wheels", "wear"): (0, 7, True), ("wheels", "tyre_pressure"): (10, 2000, False),
    ("wheels", "shear_gain"): (0.1, 10, False), ("wheels", "slide_shear"): (0, 10, False),
    ("wheels", "rolling_resistance"): (0, 0.3, False), ("wheels", "compact_depth"): (0.02, 2, False),
    ("wheels", "brake_torque"): (1, 1e6, False),
    ("axle", "y"): (-20, 20, False), ("axle", "z"): (-20, 20, False), ("axle", "track"): (0.2, 10, False),
    ("body", "mass"): (5, 100000, False), ("body", "roll_mass"): (5, 100000, False),
    ("body", "friction"): (0, 2, False), ("body", "grip_friction"): (0, 20, False),
    ("seat", "fov_deg"): (20, 120, False),
    ("engine", "start_s"): (0, 5, False), ("engine", "idle_rpm"): (300, 5000, False),
    ("engine", "rated_rpm"): (500, 10000, False), ("engine", "power"): (1000, 2e6, False),
    ("wheel_drive", "rimpull"): (1000, 2e6, False), ("wheel_drive", "rise_s"): (0, 5, False),
    ("wheel_drive", "brake_rise_s"): (0, 5, False), ("wheel_drive", "climb_boost"): (0, 10, False),
    ("wheel_drive", "top_speed"): (0.1, 60, False), ("wheel_drive", "engine_brake"): (0, 1, False),
    ("wheel_drive", "engine_drag"): (0, 2e6, False), ("wheel_drive", "engine_drag_speed"): (0.01, 20, False),
    ("wheel_drive", "engine_drag_downshift"): (0.01, 1, False), ("wheel_drive", "shuttle_brake"): (0, 1, False),
    ("wheel_drive", "stall_rpm"): (0, 10000, False), ("wheel_drive", "differential_ratio"): (0.1, 200, False),
    ("steer", "torque"): (1, 1e8, False), ("steer", "rate_deg"): (0.1, 360, False),
    ("ram", "force"): (1, 1e7, False), ("ram", "damping"): (0, 10, False),
    ("ram", "rate_deg"): (0.1, 360, False), ("ram", "lever"): (0.01, 20, False),
    ("ram", "inertia"): (0.01, 1e7, False), ("ram", "rise_s"): (0, 5, False),
    ("ram", "float_relief"): (1, 1e7, False), ("ram", "grip_hold_deg"): (0, 20, False),
    ("ram", "hung_reach"): (0.01, 20, False),
    ("pump", "relief_load"): (0, 10, False), ("pump", "power"): (1, 1e8, False), ("pump", "swash_s"): (0, 5, False),
    ("engine_voice", "gain"): (0, 20, False), ("engine_voice", "load_lift"): (0, 1, False),
    ("engine_voice", "cab_fan"): (0, 10, False), ("engine_voice", "cylinders"): (1, 8, True),
    ("engine_voice", "strokes"): (2, 4, True), ("engine_voice", "pipe_m"): (0.05, 20, False),
    ("engine_voice", "muffler_m"): (0.05, 20, False), ("engine_voice", "stack_m"): (0.05, 20, False),
    ("engine_voice", "muffler_area"): (0, 100, False), ("engine_voice", "packing_hz"): (10, 24000, False),
    ("engine_voice", "outlet_hz"): (10, 24000, False), ("engine_voice", "knock"): (0, 20, False),
    ("bogie", "pitch_max_deg"): (0, 60, False), ("bogie", "rate"): (0.01, 10, False),
    ("hooks", "ear_x"): (0.01, 5, False), ("hooks", "seat_radius"): (0.005, 1, False),
    ("tow_eye", "reach"): (0.01, 2, False), ("tow_eye", "reach_y"): (0.01, 2, False),
    ("tow_eye", "draw_rate"): (0.01, 5, False),
    ("tow_eye", "yaw_max_deg"): (1, 89, False), ("tow_eye", "pitch_max_deg"): (1, 89, False),
    ("tow_eye", "roll_max_deg"): (1, 89, False),
}
LOW_EXCLUSIVE = {("axle", "track")}          # 0.2 itself is refused, 0.21 loads
VECTOR_RANGES = {                             # each element of a 3-number list
    ("body", "center_of_mass"): (-20, 20), ("body", "inertia_box"): (0.01, 20),
}
INLINE_RANGES = {                             # fields of an inline table
    ("body", "damping"): {"linear": (0, 2), "angular": (0, 2)},
    ("seat", "spring"): {"hz": (0.1, 20), "damping": (0, 5), "travel": (0, 0.5)},
}
AXIS_RANGES = {"hz": (0.1, 100), "damping": (0, 10)}    # articulation [[joint]] axes
REFUSED_KEYS = {                              # keys the game refuses as unknown in that section
    "body": {"sharpness", "velocity_steps", "position_steps"},
    "ram": {"reach"},
    "engine_voice": {"release_s"},
}
MAX_ROWS = {"recovery": 16, "passenger_seat": 32, "lamp": 64, "light_bar": 16, "seat": 1,
            "hitch": 1, "jaw": 1}
MAX_BOXES_PER_BODY = 64
MAX_CONTROLS = 32
TOW_KINDS = ("trailer", "bale_trailer", "forward_station", "wheeled_crusher", "screener")
MESH_MAX = 16 * 1024 * 1024

ITEM_KEYS = ("name scripts tune model body joint plane ram steer roll_spring track_pair wheels axle bogie seat "
             "passenger_seat winch deck bracket coupler hooks s_pins tow_eye bucket catch control panel filter "
             "engine pump hydrostatic_drive wheel_drive road_drive grade_hold hitch container belt intake shaker "
             "jaw value tailgate recovery rings lamp wipers exhaust warning_light tell_tale hose hose_look key_fob "
             "driver screen light_bar engine_voice pump_voice track_voice klonk horn bed_voice jolt_voice "
             "drive_voice ram_voice loop_voice").split()
MOD_KEYS = {"format", "needs_build", "id", "name", "author", "version", "item", "requires"}
STOCK_IDS = set(("bale_trailer bandvagn breaker compactor dirtbike dozer excavator feeder flatrack flipper "
                 "forward_station hauler hooklift large_loader loader_planing_bucket loader_rock_bucket "
                 "medium_loader pipe pipe_small planing_bucket rock_bucket rock_claw screener snowmobile tipper "
                 "tipping_trailer truck wheeled_crusher").split())
PLAIN_NAME = re.compile(r"^[^\\/:*?\"<>|]+$")


def fmt(v):
    return "%g" % v if isinstance(v, float) else str(v)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


class Report:
    def __init__(self, mod):
        self.mod, self.errors, self.warnings = mod, [], []

    def err(self, where, msg):
        self.errors.append("%s: %s" % (where, msg))

    def warn(self, where, msg):
        self.warnings.append("%s: %s" % (where, msg))


def rows(item, key):
    v = item.get(key)
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def label(section, row, is_array):
    head = "[[%s]]" % section if is_array else "[%s]" % section
    name = row.get("name") if isinstance(row, dict) else None
    return "%s '%s'" % (head, name) if name else head


def check_range(rep, f, where, field, v, lo, hi, whole, low_excl=False):
    if whole and not (isinstance(v, int) and not isinstance(v, bool)):
        # the game wants a TOML integer: 1e9 or 2.0 are refused as "must be a whole number"
        rep.err(f, "%s %s must be a whole number" % (where, field)); return
    if not is_num(v):
        rep.err(f, "%s %s = %r is not a number" % (where, field, v)); return
    if v > hi or v < lo or (low_excl and v == lo):
        rep.err(f, "%s %s = %s is outside %s..%s%s" % (where, field, fmt(v), fmt(lo), fmt(hi),
                                                       " (and %s itself is refused)" % fmt(lo) if low_excl else ""))


def check_item(rep, folder, f, item):
    # top-level keys
    for k in item:
        if k == "drawbar":
            rep.err(f, '[drawbar] was replaced by [tow_eye]: its jack is a body on a slider [[joint]] worked by '
                       'a [[ram]] with pump = "hand" or "outlets"')
        elif k not in ITEM_KEYS:
            rep.err(f, "unknown key '%s' (an item reads name and the sections in mods.md)" % k)

    # field ranges, types and refused keys
    for sec in {s for s, _ in RANGES} | {s for s, _ in VECTOR_RANGES} | {s for s, _ in INLINE_RANGES} | set(REFUSED_KEYS):
        is_array = isinstance(item.get(sec), list)
        for row in rows(item, sec):
            if not isinstance(row, dict):
                continue
            where = label(sec, row, is_array)
            for k in REFUSED_KEYS.get(sec, ()):
                if k in row:
                    rep.err(f, "unknown key '%s' in %s" % (k, where))
            for (s, fld), (lo, hi, whole) in RANGES.items():
                if s == sec and fld in row:
                    check_range(rep, f, where, fld, row[fld], lo, hi, whole, (s, fld) in LOW_EXCLUSIVE)
            for (s, fld), (lo, hi) in VECTOR_RANGES.items():
                if s == sec and fld in row:
                    vec = row[fld]
                    if fld == "inertia_box" and isinstance(vec, list) and vec and all(isinstance(x, dict) for x in vec):
                        if not all("box" in x for x in vec):
                            rep.err(f, "%s inertia_box shapes each need a box" % where)
                        continue  # the boxes form: [{ box = [...], at = [...] }]
                    if not (isinstance(vec, list) and len(vec) == 3):
                        rep.err(f, "%s %s must be 3 numbers" % (where, fld)); continue
                    for i, v in enumerate(vec):
                        check_range(rep, f, where, "%s[%d]" % (fld, i), v, lo, hi, False)
            for (s, fld), spec in INLINE_RANGES.items():
                if s == sec and fld in row:
                    t = row[fld]
                    if not isinstance(t, dict):
                        rep.err(f, "%s %s must be a table, { ... }" % (where, fld)); continue
                    for sub, (lo, hi) in spec.items():
                        if sub in t:
                            check_range(rep, f, where, "%s %s" % (fld, sub), t[sub], lo, hi, False)

    # wheels
    w = item.get("wheels")
    if isinstance(w, dict):
        if is_num(w.get("suspension_min")) and is_num(w.get("suspension_max")) and w["suspension_min"] > w["suspension_max"]:
            rep.err(f, "[wheels] suspension_min is above suspension_max")
        if is_num(w.get("rim_radius")) and is_num(w.get("radius")) and w["rim_radius"] >= w["radius"]:
            rep.err(f, "[wheels] rim_radius must be under radius: a tyre's give runs from its tread down to its rim")
        if "brake_torque" in w and "tow_eye" not in item:
            rep.err(f, "[wheels] brake_torque on a machine with no [tow_eye]: only a towed machine states it")

    # engine voice strokes
    for ev in rows(item, "engine_voice"):
        if isinstance(ev, dict) and ev.get("strokes") == 3:
            rep.err(f, "%s strokes must be 2 or 4" % label("engine_voice", ev, True))

    # joints
    joints = {j.get("name"): j for j in rows(item, "joint") if isinstance(j, dict)}
    for j in joints.values():
        where = label("joint", j, True)
        kind = j.get("kind")
        if kind == "hinge":
            for k in ("hz", "damping"):
                if k in j:
                    rep.err(f, "unknown key '%s' in %s (a hinge has no spring)" % (k, where))
            lo, hi = j.get("min_deg"), j.get("max_deg")
            for k, v in (("min_deg", lo), ("max_deg", hi)):
                if v is not None:
                    check_range(rep, f, where, k, v, -360, 360, False)
            if is_num(lo) and is_num(hi) and not j.get("turns"):
                if hi - lo > 350:
                    rep.err(f, "%s stops are %s deg apart: at most 350 (or turns = true)" % (where, fmt(hi - lo)))
                sd = j.get("start_deg")
                if is_num(sd) and not lo <= sd <= hi:
                    rep.err(f, "%s start_deg = %s is outside its own %s..%s" % (where, fmt(sd), fmt(lo), fmt(hi)))
        if kind == "articulation":
            axes = j.get("axes", [])
            if not (isinstance(axes, list) and len(axes) == 2):
                rep.err(f, "%s: an articulation has exactly 2 axes (add a tiny roll axis of +-1 deg)" % where)
            for ax in axes if isinstance(axes, list) else []:
                if isinstance(ax, dict):
                    for k, (lo, hi) in AXIS_RANGES.items():
                        if k in ax:
                            check_range(rep, f, "%s axis '%s'" % (where, ax.get("name", "?")), k, ax[k], lo, hi, False)

    # rams
    for r in rows(item, "ram"):
        if not isinstance(r, dict):
            continue
        where = label("ram", r, True)
        if "relief" in r and "force" in r:
            rep.err(f, "%s has relief and force: state one, not both" % where)
        if "float_damping" in r and "float_carry" not in r:
            rep.err(f, "%s has float_damping without float_carry" % where)
        if "own_flow" in r and not isinstance(r["own_flow"], bool):
            rep.err(f, "%s own_flow must be true or false" % where)
        jname = r.get("joint")
        jrow = joints.get(jname.split(".")[0]) if isinstance(jname, str) else None  # "joint" or "joint.axis"
        if jname is not None and jrow is None:
            rep.warn(f, "%s joint '%s' names no [[joint]]" % (where, jname))
        slider = isinstance(jrow, dict) and jrow.get("kind") == "slider"
        if r.get("pump") == "hand":
            if "force" in r:
                rep.err(f, "unknown key 'force' in %s (a hand ram is a screw: no force)" % where)
            # a slider's speed is rate (m/s); a hinge or gimbal axis takes rate_deg, as the game's wheeled crusher pads do
            speed = "rate" if slider else "rate_deg"
            if jrow is not None and speed not in r:
                rep.err(f, "%s %s is missing (a hand ram needs one)" % (where, speed))
        elif r.get("pump") == "outlets":
            if "tow_eye" not in item:
                rep.err(f, "%s pump = 'outlets' on an item with no [tow_eye]: nothing would feed it" % where)
            if "ask" in r:
                rep.err(f, "%s pump = 'outlets' has an ask: the carrier's lever works it" % where)
        if r.get("pump") not in ("hand", "outlets"):
            if "rate" in r and not slider:
                rep.err(f, "unknown key 'rate' in %s (a slider's ram takes rate in m/s, others rate_deg)" % where)
            if "rate_deg" in r and slider:
                rep.warn(f, "%s works a slider: its speed is rate (m/s), not rate_deg" % where)

    # row counts
    for sec, most in MAX_ROWS.items():
        n = len(rows(item, sec))
        if n > most:
            rep.err(f, "%d [[%s]] rows: at most %d" % (n, sec, most))
    if len(rows(item, "control")) > MAX_CONTROLS:
        rep.err(f, "%d [[control]] rows: an item has at most %d on a channel" % (len(rows(item, "control")), MAX_CONTROLS))
    for b in rows(item, "body"):
        if isinstance(b, dict) and isinstance(b.get("shape"), list):
            nb = sum(1 for s in b["shape"] if isinstance(s, dict) and "box" in s)
            if nb > MAX_BOXES_PER_BODY:
                rep.err(f, "%s's shapes are %d boxes: a body has at most %d" % (label("body", b, True), nb, MAX_BOXES_PER_BODY))

    # towed machines
    te = item.get("tow_eye")
    if isinstance(te, dict):
        if "like" in te and te["like"] not in TOW_KINDS:
            rep.err(f, "[tow_eye] like = '%s': a pin takes %s" % (te["like"], ", ".join(TOW_KINDS)))
        if "seat" in item:
            rep.err(f, "[tow_eye] beside [[seat]]: a towed machine has no seat of its own")
        if "track_pair" in item:
            rep.err(f, "[tow_eye] beside [[track_pair]]: a towed machine stands on its tyres")
        if "axle" not in item:
            rep.err(f, "[tow_eye] without an [[axle]]: a towed machine stands on its tyres")
        jack = te.get("jack")
        if jack is not None and not isinstance(jack, str):
            rep.err(f, "[tow_eye] jack must be a joint's name, in quotes")
        elif jack is not None:
            if jack not in joints:
                rep.err(f, "[tow_eye] jack = '%s' names no [[joint]] (it names the jack's slider joint, not its body)" % jack)
            else:
                jj = joints[jack]
                if jj.get("kind") != "slider":
                    rep.err(f, "[tow_eye] jack '%s' is no slider: a jack's leg winds straight down" % jack)
                if jj.get("axis") not in (None, [0, -1, 0]):
                    rep.warn(f, "[tow_eye] jack '%s' axis should be [0, -1, 0]" % jack)
                if not any(isinstance(r, dict) and r.get("joint") == jack and r.get("pump") in ("hand", "outlets")
                           for r in rows(item, "ram")):
                    rep.err(f, "[tow_eye] jack '%s' has no [[ram]] with pump = \"hand\" or \"outlets\"" % jack)
        for a in rows(item, "axle"):
            if isinstance(a, dict) and a.get("mount") == "strut":
                rep.err(f, "[[axle]] '%s' is strut-mounted beside [tow_eye]: use mount = \"tyre\"" % a.get("name", "?"))

    # files
    model = item.get("model")
    if isinstance(model, dict):
        for k, ext in (("file", ".mesh"), ("rig", ".toml"), ("walk", ".toml"), ("coarse", ".coarse")):
            v = model.get(k)
            if v is None:
                continue
            if not (isinstance(v, str) and PLAIN_NAME.match(v) and v.endswith(ext)):
                rep.err(f, "[model] %s '%s' must be a plain %s file name in the mod's folder" % (k, v, ext)); continue
            p = os.path.join(folder, v)
            if not os.path.isfile(p):
                rep.err(f, "[model] %s '%s' is missing from the mod folder" % (k, v))
            elif k == "file" and os.path.getsize(p) > MESH_MAX:
                rep.err(f, "[model] file '%s' is %.1f MiB: at most 16 MiB" % (v, os.path.getsize(p) / 2**20))
    scripts = item.get("scripts")
    if isinstance(scripts, dict):
        for k in ("step", "render", "cab"):
            v = scripts.get(k)
            if v is None:
                continue
            if not (isinstance(v, str) and PLAIN_NAME.match(v) and v.endswith(".luau")):
                rep.err(f, "[scripts] %s '%s' must be a plain .luau file name in the mod's folder" % (k, v))
            elif not os.path.isfile(os.path.join(folder, v)):
                rep.err(f, "[scripts] %s '%s' is missing from the mod folder" % (k, v))
        if "cab" in scripts and "seat" not in item:
            rep.warn(f, "[scripts] cab on an item with no seat never runs")
    needs_step = [s for s in ("belt", "intake", "shaker", "jaw", "value") if s in item]
    if needs_step and not (isinstance(scripts, dict) and "step" in scripts):
        rep.warn(f, "[[%s]] only runs from a step script, and this item has none" % needs_step[0])


def check_wavs(rep, folder):
    for fn in os.listdir(folder):
        if not fn.lower().endswith(".wav"):
            continue
        if not 5 <= len(fn.encode("utf-8")) <= 64:
            rep.warn(fn, "voice file names are 5 to 64 bytes")
        try:
            with wave.open(os.path.join(folder, fn)) as w:
                if w.getsampwidth() != 2:
                    rep.err(fn, "only 16-bit PCM .wav is read (this one is %d-bit)" % (8 * w.getsampwidth()))
        except (wave.Error, EOFError) as e:
            rep.err(fn, "not a plain PCM .wav (%s)" % e)


def check_mod(folder):
    folder = os.path.abspath(folder)
    rep = Report(os.path.basename(folder))
    mt = os.path.join(folder, "mod.toml")
    if not os.path.isfile(mt):
        rep.err("mod.toml", "missing"); return rep
    try:
        mod = tomllib.load(open(mt, "rb"))
    except tomllib.TOMLDecodeError as e:
        rep.err("mod.toml", "is not valid TOML: %s" % e); return rep

    for k in mod:
        if k not in MOD_KEYS:
            rep.err("mod.toml", "unknown key '%s'" % k)
    if mod.get("format") != 2:
        rep.err("mod.toml", "format = %s: this game reads 2" % mod.get("format"))
    mid = mod.get("id")
    if not isinstance(mid, str) or not mid:
        rep.err("mod.toml", "id is missing")
    elif re.search(r"_\d+$", mid):
        rep.err("mod.toml", "id '%s' ends in _ and digits, which the game keeps for a second machine of a kind" % mid)
    name = mod.get("name")
    if not isinstance(name, str) or not 1 <= len(name.encode("utf-8")) <= 64:
        rep.err("mod.toml", "name must be 1 to 64 bytes")
    v = mod.get("version")
    if not isinstance(v, int) or isinstance(v, bool):
        rep.err("mod.toml", "version must be a whole number")
    elif not 0 <= v <= 2147483647:
        rep.err("mod.toml", "version = %d is outside 0..2147483647" % v)
    if "needs_build" in mod:
        rep.warn("mod.toml", "needs_build is set: fine in a downloaded preview; in your own folder take it out (a preview of a mod that has it is refused)")

    items = mod.get("item", [])
    if not isinstance(items, list):
        rep.err("mod.toml", "item must be [[item]] tables, one per item (not [item] or item = ...)"); items = []
    if not items:
        rep.warn("mod.toml", "no [[item]]: the mod adds nothing")
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            rep.err("mod.toml", "item must be [[item]] tables, one per item"); continue
        iid, ifile = it.get("id"), it.get("file")
        if not iid or not ifile:
            rep.err("mod.toml", "an [[item]] needs id and file"); continue
        if not (isinstance(iid, str) and isinstance(ifile, str)):
            rep.err("mod.toml", "an [[item]]'s id and file are text, in quotes"); continue
        if iid in seen:
            rep.err("mod.toml", "item id '%s' is in the mod twice" % iid)
        seen.add(iid)
        if iid in STOCK_IDS:
            rep.err("mod.toml", "item id '%s' is the game's own" % iid)
        if re.search(r"_\d+$", iid):
            rep.err("mod.toml", "item id '%s' ends in _ and digits" % iid)
        if not (PLAIN_NAME.match(ifile) and ifile.endswith(".toml") and ifile not in ("mod.toml", "workshop.toml")):
            rep.err("mod.toml", "[[item]] file '%s' must be a plain .toml file name in the mod's folder" % ifile); continue
        p = os.path.join(folder, ifile)
        if not os.path.isfile(p):
            rep.err("mod.toml", "[[item]] file '%s' is missing" % ifile); continue
        try:
            item = tomllib.load(open(p, "rb"))
        except tomllib.TOMLDecodeError as e:
            rep.err(ifile, "is not valid TOML: %s" % e); continue
        check_item(rep, folder, ifile, item)
    check_wavs(rep, folder)
    return rep


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 2
    if argv[0] == "--all":
        if len(argv) != 2 or not os.path.isdir(argv[1]):
            print("usage: check_mod.py --all <mods folder>"); return 2
        folders = sorted(os.path.join(argv[1], d) for d in os.listdir(argv[1])
                         if os.path.isfile(os.path.join(argv[1], d, "mod.toml")))
    else:
        folders = argv
    bad = 0
    print("Dirt Town mod check, rules from build %s\n" % BUILD)
    for folder in folders:
        rep = check_mod(folder)
        state = "ERRORS" if rep.errors else ("ok, with warnings" if rep.warnings else "ok")
        print("%s: %s" % (rep.mod, state))
        for e in rep.errors:
            print("  ERROR  " + e)
        for w in rep.warnings:
            print("  warn   " + w)
        bad += bool(rep.errors)
    if len(folders) > 1:
        print("\n%d mod(s) checked, %d with errors." % (len(folders), bad))
    if bad:
        print("The game stops at the first error; fix them all, then read dirttown.log after a restart.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
