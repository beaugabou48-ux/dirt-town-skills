#!/usr/bin/env python3
"""Check a Dirt Town Workshop mod (format 2) before starting the game.

The game refuses a mod at its FIRST error. This script lists the errors it knows all at once,
using rules measured in game (build 0.2.0 8bc760ee0dcf, the public build of Dec 2026).

  ERROR = the game would refuse the mod.
  warn  = the mod may load, but something looks wrong: a name that leads nowhere, a likely typo.

It does not know every rule. "ok" means no known problem, and the game's log stays the final word.

Usage:
    python check_mod.py <mod folder> [<mod folder> ...]
    python check_mod.py --all <mods folder>      # every mod in a folder, e.g. %APPDATA%\\Dirt Town\\<id>\\mods

Needs Python 3.11 or newer (for tomllib). No other packages.
Exit code: 0 = no errors, 1 = errors found, 2 = bad usage.
"""
import difflib
import json
import os
import re
import sys
import wave

try:
    import tomllib
except ImportError:  # Python < 3.11
    print("check_mod.py needs Python 3.11 or newer (tomllib).", file=sys.stderr)
    sys.exit(2)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import check_mesh                     # optional: reads the .mesh file
except ImportError:
    check_mesh = None
try:                                      # optional: the field names of every section, for typos
    _k = json.load(open(os.path.join(HERE, "mod_keys.json"), encoding="utf-8"))
    KNOWN_KEYS, SURE_KEYS, SCHEMA = _k["keys"], set(_k["sure"]), _k.get("schema", {})
except (OSError, ValueError, KeyError):
    KNOWN_KEYS, SURE_KEYS, SCHEMA = {}, set(), {}

BUILD = "0.2.0 (8bc760ee0dcf)"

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
RANGES.update({
    ("belt", "speed"): (0.1, 10, False), ("belt", "area"): (0.001, 2, False),
    ("belt", "rider_lift"): (0, 0.5, False), ("belt", "drop"): (0, 5, False),
    ("intake", "rate"): (1, 5000, False), ("intake", "take_depth"): (0.01, 40, False),
    ("shaker", "rim"): (0, 40, False), ("shaker", "hop_mps"): (0, 10, False), ("shaker", "hop_s"): (0.02, 10, False),
    ("shaker", "hop_spin"): (0, 20, False), ("shaker", "hop_in"): (0, 2, False),
    ("jaw", "reach"): (0, 5, False), ("jaw", "lift"): (0, 5, False), ("jaw", "chamber"): (0, 20, False),
    ("jaw", "whole_m3"): (0.001, 100, False), ("jaw", "break_s"): (0.01, 60, False), ("jaw", "break_lift"): (0, 5, False),
    ("jaw", "break_throw"): (0, 1, False), ("jaw", "rate_lps"): (1, 5000, False), ("jaw", "yield"): (0.1, 10, False),
    ("panel", "reach"): (0.3, 5, False), ("panel", "reach_up"): (0.5, 5, False),
})
# rows whose whole field list was tested: (fields, required fields)
PLANT = {
    "belt": ("name body loop speed area rider_lift hood drop", "name loop speed area hood"),
    "intake": ("name body at half rate onto crush take_depth", "name at half rate onto"),
    "shaker": ("name body at half rim hop_mps hop_s hop_spin hop_in also metal", "name at half rim hop_mps hop_s"),
    "jaw": ("name body onto at half reach lift chamber fit whole_m3 break_s break_lift break_throw rate_lps yield crush draw",
            "name onto at half reach lift fit whole_m3 yield"),
    "panel": ("name at body reach reach_up controls lead", "name at controls"),
}
# fields the game says "is missing" about, measured by taking them out one at a time
REQUIRED = {
    "model": "file", "body": "name mass shape", "wheels": "radius width", "axle": "name body y z track", "tow_eye": "eye",
    "control": "name kind label", "joint": "name kind parent child at", "seat": "name body eye", "engine": "name",
    "wheel_drive": "name engine axles throttle rimpull top_speed", "steer": "name joint torque rate_deg",
    "driver": "seat clip on hands feet", "bogie": "name axles pitch_max_deg rate", "engine_voice": "name engine",
    "pump": "name engine", "ram": "name joint", "recovery": "body side at", "lamp": "part at aim",
    "warning_light": "part at", "exhaust": "part at aim",
}
KINDS = {"control": ("axis", "hold", "press", "toggle", "select"), "joint": ("hinge", "slider", "gimbal", "articulation")}
ENUMS = {            # the game's own word lists
    ("engine_voice", "ignition"): ("spark", "compression"), ("lamp", "kind"): ("tail", "marker", "backup"),
    ("recovery", "side"): ("front", "rear", "left", "right"), ("axle", "mount"): ("strut", "tyre", "oscillating"),
}
NESTED_REQUIRED = {  # fields of the tables inside a row
    "joint.axes[]": "name axis", "driver.hands[]": "part mark",
}
THREE_NUMBERS = {("tow_eye", "eye"), ("seat", "eye"), ("joint", "at"), ("joint", "axis"), ("lamp", "at"), ("lamp", "aim"),
                 ("recovery", "at"), ("exhaust", "at"), ("exhaust", "aim"), ("warning_light", "at")}
SPECIAL = {"ram.pump": ("hand", "outlets")}      # words that stand where a name would
SCHEMA_SURE = 5      # a field seen this often in items that load: a different shape is an error, not a warning
PLANT_VECTORS = {   # (count, low, high)
    ("intake", "at"): (3, -20, 20), ("intake", "half"): (3, 0.01, 20), ("shaker", "at"): (3, -20, 20),
    ("shaker", "half"): (3, 0.05, 20), ("panel", "at"): (3, -20, 20), ("jaw", "at"): (3, -20, 20),
    ("jaw", "half"): (2, 0.05, 10), ("jaw", "fit"): (2, 0.01, 20),
}
JAW_DRAW = {"stroke_s": (0.01, 10), "parts": (2, 6), "least_m3": (0, 100)}
RIG_KEYS = {   # tables of rig.toml whose whole key list is known; <loop>_ stands for the loop's name
    "loop": "parts axis_x axis_y axis_z points length segments thickness width",
    "road_wheel": "part wheel", "_segment": "node index", "_support": "kind part z y r", "_pulley": "node radius_m",
}
SUPPORT_KINDS = ("plain", "idler", "return", "drive", "bend")
BESIDE_HOOKS = set("name body joint ram control value scripts model bucket catch recovery hooks tune".split())
MAX_STATE_SLOTS = 32
SIGNAL_FIELDS = ("ask", "held", "run", "throttle", "brake", "park", "load_sense")
MACHINE_CALLS = set("""running time is_copy occupied stalled towing coupled stream_held start_range top_speed throttle braking
    forward_speed track_speed brake_share engine pump_load drive_load cut_force joint joint_speed joint_range joint_load joint_ask
    axis lever pressed latch release worked ram belt intake shaker jaw value grade part voice hands stick roller impacts contacts
    chains chain_pull rpm load speed toast lamp beacon spec toml body tune""".split())

LOW_EXCLUSIVE = {("axle", "track")}          # 0.2 itself is refused, 0.21 loads
VECTOR_RANGES = {                             # each element of a 3-number list
    ("body", "center_of_mass"): (-20, 20), ("body", "inertia_box"): (0.01, 20),
}
INLINE_RANGES = {                             # fields of an inline table
    ("body", "damping"): {"linear": (0, 2), "angular": (0, 2)},
    ("body", "nose"): {"rise": (0.01, 10), "run": (0.01, 10)},
    ("seat", "spring"): {"hz": (0.1, 20), "damping": (0, 5), "travel": (0, 0.5)},
}
AXIS_RANGES = {"hz": (0.1, 100), "damping": (0, 10), "min_deg": (-175, 175), "max_deg": (-175, 175)}    # articulation [[joint]] axes
REFUSED_KEYS = {                              # keys the game refuses as unknown in that section
    "body": {"sharpness", "velocity_steps", "position_steps"},
    "ram": {"reach"},
    "engine_voice": {"release_s"},
}
MAX_ROWS = {"recovery": 16, "passenger_seat": 32, "lamp": 64, "light_bar": 16, "seat": 1, "driver": 1,
            "hitch": 1, "engine": 1, "pump": 1, "container": 1, "tailgate": 1, "jaw": 1, "belt": 2, "intake": 4, "shaker": 4, "panel": 4}
MAX_BOXES_PER_BODY = 64
MAX_CONTROLS = 32
TOW_KINDS = ("trailer", "bale_trailer", "forward_station", "wheeled_crusher", "screener")
MESH_MAX = 16 * 1024 * 1024
KB, MB = 1024, 1024 * 1024
FILE_MAX = {"mod.toml": 64 * KB, "item": 256 * KB, "script": 64 * KB, "coarse": 8 * MB, "walk": MB, "rig": MB, "wav": 4 * MB}
MOD_MAX, VOICES_MAX, VOICE_FILES_MAX = 256 * MB, 16 * MB, 64
WAV_HZ, WAV_S = (8000, 96000), (0.05, 60)
GUIDE = "(from the developers' mod guide; we have not measured it)"
GOOD_ID = re.compile(r"[a-z][a-z0-9_]{0,31}")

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
                 "trailer truck wheeled_crusher").split())   # the kinds, not the file names: the stock trailer's is `trailer`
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


def check_id(rep, what, v):
    """Mod and item ids: the game's own words are 'must start with a letter a-z', 'must hold only a-z, 0-9 and _'."""
    if not GOOD_ID.fullmatch(v):
        rep.err("mod.toml", "%s '%s' must be 1 to 32 characters, start with a letter a-z and hold only a-z, 0-9 and _" % (what, v))
    if re.search(r"_\d+$", v):
        rep.err("mod.toml", "%s '%s' ends in _ and digits, which the game keeps for a second machine of a kind" % (what, v))


def check_size(rep, folder, fn, kind):
    n, most = os.path.getsize(os.path.join(folder, fn)), FILE_MAX[kind]
    if n > most:
        rep.err(fn, "is %d KB: at most %d KB" % (-(-n // KB), most // KB))


def rows(item, key):
    v = item.get(key)
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


NAME_FIELDS = set("name body joint parent child part engine seat loop pump node onto".split())
NAME_LISTS = {"axles", "controls", "parts"}


def tidy(rep, f, item):
    """Say which names are lists or tables, and return a copy where they are text, so every check can look names up."""
    odd = lambda v: isinstance(v, (list, dict))

    def one(sec, row, is_array):
        if not isinstance(row, dict):
            return row
        row = dict(row)
        for k, v in row.items():
            if k in NAME_FIELDS and odd(v):
                row[k] = str(v); rep.err(f, "%s %s must be one name, in quotes" % ("[[%s]]" % sec if is_array else "[%s]" % sec, k))
            elif k in NAME_LISTS and isinstance(v, list) and any(odd(x) for x in v):
                row[k] = [str(x) if odd(x) else x for x in v]
                rep.err(f, "%s %s must be a list of names, in quotes" % (label(sec, row, is_array), k))
            elif k == "axes" and sec == "joint" and not isinstance(v, list):
                row[k] = []; rep.err(f, "%s axes must be a list of tables" % label(sec, row, is_array))
        return row

    out = {}
    for sec, v in item.items():
        out[sec] = [one(sec, r, True) for r in v] if isinstance(v, list) else one(sec, v, False)
    if "tune" in out and not isinstance(out["tune"], dict):
        out["tune"] = {}; rep.err(f, "[tune] must be a table of named numbers")
    return out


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
            rep.err(f, "%s joint = '%s' names no [[joint]]" % (where, jname))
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
        eye = te.get("eye")
        if isinstance(eye, list) and len(eye) == 3 and is_num(eye[2]) and eye[2] <= 0:
            rep.warn(f, "[tow_eye] eye z = %s: the eye stands ahead of the axle line, so z is over 0 %s" % (fmt(eye[2]), GUIDE))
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
            elif k != "file":
                check_size(rep, folder, v, k)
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
            else:
                check_size(rep, folder, v, "script")
        if "cab" in scripts and "seat" not in item:
            rep.warn(f, "[scripts] cab on an item with no seat never runs")
    for e in rows(item, "engine"):
        if isinstance(e, dict) and "seat" not in e and "run" not in e:
            rep.err(f, "[[engine]] '%s' has neither a seat nor a run: nothing would start it" % e.get("name", "?"))
        if isinstance(e, dict) and "seat" in e and "run" in e:
            rep.err(f, "[[engine]] '%s' has both a seat and a run: use one" % e.get("name", "?"))
    engines = {e["name"]: e for e in rows(item, "engine") if isinstance(e, dict) and isinstance(e.get("name"), str)}
    for w in rows(item, "wheel_drive"):
        if isinstance(w, dict) and is_num(w.get("stall_rpm")) and w["stall_rpm"] != 0 and isinstance(w.get("engine"), str):
            e = engines.get(w["engine"], {}); lo, hi = e.get("idle_rpm"), e.get("rated_rpm")
            if is_num(lo) and is_num(hi) and not lo <= w["stall_rpm"] <= hi:
                rep.err(f, "%s stall_rpm = %s is outside its engine's idle_rpm %s to rated_rpm %s (or 0)" % (
                    label("wheel_drive", w, True), fmt(w["stall_rpm"]), fmt(lo), fmt(hi)))
    if len(rows(item, "body")) > 33:
        rep.warn(f, "%d [[body]] rows: at most 33 %s" % (len(rows(item, "body")), GUIDE))
    if not (isinstance(scripts, dict) and "step" in scripts):
        for s in ("belt", "intake", "shaker", "jaw"):
            if s in item:
                rep.err(f, "[[%s]] on an item with no [scripts] step: nothing would ever start it" % s)
        if "value" in item:
            rep.warn(f, "[[value]] is only set from a step script, and this item has none")
    check_shape(rep, folder, f, item)
    rig = check_plant(rep, folder, f, item)
    parts = set()
    mf = item["model"].get("file") if isinstance(item.get("model"), dict) else None
    if check_mesh and isinstance(mf, str) and os.path.isfile(os.path.join(folder, mf)):
        info, errs = check_mesh.read(os.path.join(folder, mf))
        for e in errs:
            rep.err(mf, e)
        if info.get("flipped", 0) > info["tris"] * 0.02:
            rep.warn(mf, "%d of %d triangles face inward, and would not be drawn from outside" % (info["flipped"], info["tris"]))
        parts = {n for n, _ in info["parts"]}
    check_names(rep, folder, f, item, rig, parts)
    check_general(rep, f, item, parts)


def check_plant(rep, folder, f, item):
    """Belts, intakes, shakers, jaws and panels: every rule here was measured in game."""
    if "hooks" in item:
        for k in item:
            if k in ITEM_KEYS and k not in BESIDE_HOOKS:
                rep.err(f, "[hooks] beside %s: an item with hooks takes only %s" % (k, ", ".join(sorted(BESIDE_HOOKS - {"hooks"}))))
    names = {}
    belts = {b.get("name") for b in rows(item, "belt") if isinstance(b, dict)}
    controls = {c.get("name") for c in rows(item, "control") if isinstance(c, dict)}
    for sec, (fields, required) in PLANT.items():
        for r in rows(item, sec):
            if not isinstance(r, dict):
                continue
            where = label(sec, r, True)
            for k in r:
                if k not in fields.split():
                    rep.err(f, "unknown key '%s' in %s%s" % (k, where, hint(k, fields.split())))
            for k in required.split():
                if k not in r:
                    rep.err(f, "%s %s is missing" % (where, k))
            for (s, fld), (n, lo, hi) in PLANT_VECTORS.items():
                if s == sec and fld in r:
                    v = r[fld]
                    if not (isinstance(v, list) and len(v) == n and all(is_num(x) for x in v)):
                        rep.err(f, "%s %s must be %d numbers" % (where, fld, n)); continue
                    for i, x in enumerate(v):
                        check_range(rep, f, where, "%s[%d]" % (fld, i), x, lo, hi, False)
            if sec != "panel" and r.get("name") is not None:
                if r["name"] in names:
                    rep.err(f, "%s: '%s' is already a [[%s]]'s name" % (where, r["name"], names[r["name"]]))
                names[r["name"]] = sec
            if "onto" in r and r["onto"] not in belts:
                rep.err(f, "%s onto '%s' names no [[belt]]" % (where, r["onto"]))
    for r in rows(item, "belt"):
        h = r.get("hood") if isinstance(r, dict) else None
        if h is not None:
            for k in ("front", "foot"):
                if not isinstance(h, dict) or k not in h:
                    rep.err(f, "%s hood needs { front, foot }" % label("belt", r, True)); break
                check_range(rep, f, label("belt", r, True), "hood " + k, h[k], -5, 5, False)
    for r in rows(item, "jaw"):
        if not isinstance(r, dict):
            continue
        if "crush" in r and not isinstance(r["crush"], bool):
            rep.err(f, "%s crush must be true or false" % label("jaw", r, True))
        d = r.get("draw")
        if isinstance(d, dict):
            for k, (lo, hi) in JAW_DRAW.items():
                if k in d:
                    check_range(rep, f, label("jaw", r, True), "draw " + k, d[k], lo, hi, False)
            for k in ("fixed_top", "fixed_foot", "swing_top", "swing_foot"):
                for i, x in enumerate(d.get(k) if isinstance(d.get(k), list) else []):
                    check_range(rep, f, label("jaw", r, True), "draw %s[%d]" % (k, i), x, -20, 20, False)
    for r in rows(item, "panel"):
        for c in (r.get("controls") if isinstance(r, dict) and isinstance(r.get("controls"), list) else []):
            if c not in controls:
                rep.err(f, "%s controls names '%s', no [[control]]" % (label("panel", r, True), c))
    for r in rows(item, "value"):
        for k in r if isinstance(r, dict) else ():
            if KNOWN_KEYS.get("value") and k not in KNOWN_KEYS["value"]:
                rep.err(f, "unknown key '%s' in %s" % (k, label("value", r, True)))
    slots = len(rows(item, "value")) + 2 * len(rows(item, "bogie")) + len(rows(item, "road_drive"))
    slots += sum(1 for a in rows(item, "axle") if isinstance(a, dict) and a.get("mount") == "oscillating")
    for j in rows(item, "joint"):
        slots += 2 if isinstance(j, dict) and j.get("kind") == "articulation" else 1
    if slots > MAX_STATE_SLOTS:
        rep.err(f, "about %d state slots (joints, bogies, values…): a machine has at most %d" % (slots, MAX_STATE_SLOTS))

    model = item.get("model") if isinstance(item.get("model"), dict) else {}
    rig = None
    if isinstance(model.get("rig"), str) and os.path.isfile(os.path.join(folder, model["rig"])):
        try:
            rig = tomllib.load(open(os.path.join(folder, model["rig"]), "rb"))
        except tomllib.TOMLDecodeError as e:
            rep.err(model["rig"], "is not valid TOML: %s" % e)
    for b in rows(item, "belt"):
        if not isinstance(b, dict):
            continue
        where, lname = label("belt", b, True), b.get("loop")
        if "rig" not in model:
            rep.err(f, "%s and no [model] rig: its loop is a [loop] of the rig file" % where); continue
        if rig is None or not isinstance(lname, str):
            continue
        loop = rig.get("loop", {}).get(lname) if isinstance(rig.get("loop"), dict) else None
        rf = model["rig"]
        if not isinstance(loop, dict):
            rep.err(f, "%s loop = '%s' names no [loop.%s] of %s" % (where, lname, lname, rf)); continue
        pts = loop.get("points", [])
        for i, q in enumerate(pts if isinstance(pts, list) else []):
            if not (isinstance(q, list) and len(q) == 3 and all(is_num(x) for x in q)):
                rep.err(rf, "[loop.%s] points[%d] must be [z, y, part], three numbers" % (lname, i)); break
        segs, sups = rows(rig, lname + "_segment"), rows(rig, lname + "_support")
        if not segs:
            rep.err(rf, "[[%s_segment]] is missing: one row per slat" % lname)
        elif len(segs) < 3:
            rep.err(rf, "%d [[%s_segment]] rows: a belt's loop has at least 3 segments" % (len(segs), lname))
        if not sups:
            rep.err(rf, "[[%s_support]] is missing" % lname)
        elif not any(isinstance(s, dict) and s.get("kind") == "drive" for s in sups):
            rep.err(rf, "[loop.%s] has no \"drive\" support: its head pulley" % lname)
        for i, s in enumerate(segs):
            if not isinstance(s, dict) or "node" not in s:
                rep.err(rf, "[[%s_segment]] %d node is missing" % (lname, i + 1)); break
            if isinstance(loop.get("parts"), list) and s["node"] in loop["parts"]:
                rep.err(rf, "[[%s_segment]] %d names part '%s', which the loop names already" % (lname, i + 1, s["node"])); break
    return rig


def unit_names(item):
    """{section: names of its rows}"""
    return {sec: {r["name"] for r in (v if isinstance(v, list) else [v]) if isinstance(r, dict) and isinstance(r.get("name"), str)}
            for sec, v in item.items() if isinstance(v, (list, dict)) and sec not in ("tune", "scripts")}


def kind_of(v):
    """n number, b true/false, s text, d table, v3 three numbers, S texts, D tables, 0 empty list, L a mix"""
    if isinstance(v, bool): return "b"
    if is_num(v): return "n"
    if isinstance(v, str): return "s"
    if isinstance(v, dict): return "d"
    if not v: return "0"
    if all(is_num(x) for x in v): return "v%d" % len(v)
    return "S" if all(isinstance(x, str) for x in v) else "D" if all(isinstance(x, dict) for x in v) else "L"


def is_signal(s, names):
    m = re.fullmatch(r"(?:not )?(\w+)\.(\w+)", s)
    return bool(m) and any(m.group(1) in ns for ns in names.values())


def walk_fields(item, skip=("name", "label", "key", "pad", "stick", "ends")):
    """(path, value) of every field: 'ram.joint', 'joint.axes[].axis', 'model.frames[].body'"""
    def inside(path, row):
        for k, v in row.items():
            if k in skip:
                continue
            yield "%s.%s" % (path, k), v
            if isinstance(v, dict):
                yield from inside("%s.%s" % (path, k), v)
            elif isinstance(v, list):
                for x in v:
                    if isinstance(x, dict):
                        yield from inside("%s.%s[]" % (path, k), x)
    for sec, v in item.items():
        if sec in ("tune", "scripts") or not isinstance(v, (list, dict)):
            continue
        for r in v if isinstance(v, list) else [v]:
            if isinstance(r, dict):
                yield from inside(sec, r)


def schema_errors(item, schema, parts):
    """(path, message, sure) where a field has another shape than in every item we know that loads."""
    names = unit_names(item)
    for path, v in walk_fields(item):
        spec = schema.get(path)
        if not spec:
            continue
        kind, seen, sure = kind_of(v), spec["t"], spec["n"] >= SCHEMA_SURE
        said = lambda what: (path, "%s %s" % (path, what), sure)
        lengths = [t for t in seen if t[0] == "v"]
        if kind == "0":
            if "empty" not in spec and any(t[0] in "vSDL" for t in seen):
                yield said("is empty")
            continue
        if kind not in seen:
            if kind[0] == "v" and lengths:
                if len(lengths) == 1 and lengths[0] in ("v2", "v3"):
                    yield path, "%s must be %s numbers, not %s" % (path, lengths[0][1:], kind[1:]), sure and lengths[0] == "v3"
                continue
            if kind == "n" and spec.get("sig"):
                continue       # a signal may be a number
            words = {"n": "a number", "b": "true or false", "s": "text", "d": "a table { ... }", "S": "a list of texts", "D": "a list of tables"}
            what = "%s is %s, and everywhere else it is %s" % (path, words.get(kind, "a list"), " or ".join(sorted({words.get(t, "a list of numbers") for t in seen})))
            yield path, what, sure and kind != "d" and "d" not in seen      # some fields also take a table
            continue
        for s in [v] if kind == "s" else v if kind == "S" else []:
            if s in SPECIAL.get(path, ()):
                continue
            if "ref" in spec and not any(s in names.get(sec, ()) for sec in spec["ref"]):
                yield said("= '%s' names no %s" % (s, " or ".join("[[%s]]" % x for x in spec["ref"][:3])))
            elif "sig" in spec and not is_signal(s, names):
                yield said("= '%s' is no signal of this item: write '<unit>.<output>'" % s)
            elif "part" in spec and parts and s not in parts:
                yield said("= '%s' names no part of the model" % s)
        if kind == "v3" and "unit" in spec and abs(sum(x * x for x in v) ** 0.5 - 1) > 0.01:
            yield said("has length %.3g: it must be a unit vector, within 1%% of length 1" % sum(x * x for x in v) ** 0.5)


def check_general(rep, f, item, parts):
    """Rules that hold in every section."""
    said = set()
    for path, msg, sure in schema_errors(item, SCHEMA, parts):
        if msg not in said:
            said.add(msg); (rep.err if sure else rep.warn)(f, msg)
    for sec, v in item.items():
        seen = set()
        for r in v if isinstance(v, list) else [v]:
            if not isinstance(r, dict):
                continue
            n, where = r.get("name"), label(sec, r, isinstance(v, list))
            if isinstance(n, str) and n in seen and (sec not in PLANT or sec == "panel"):
                rep.err(f, "[[%s]] '%s' is already a [[%s]]'s name" % (sec, n, sec))
            seen.add(n)
            for a in r:        # min_x and max_x, or x_min and x_max
                b = "max" + a[3:] if a.startswith("min_") else a[:-3] + "max" if a.endswith("_min") else None
                if b in r and is_num(r[a]) and is_num(r[b]) and r[a] > r[b] and a != "suspension_min":
                    rep.err(f, "%s %s = %s is over %s = %s" % (where, a, fmt(r[a]), b, fmt(r[b])))
            for (s, k), words in ENUMS.items():
                if s == sec and k in r and r[k] not in words:
                    rep.err(f, "%s %s = '%s': it is one of %s" % (where, k, r[k], ", ".join(words)))
    for c in rows(item, "control"):
        if isinstance(c, dict) and c.get("kind") == "select" and isinstance(c.get("positions"), list) and is_num(c.get("start")):
            if not 0 <= c["start"] < len(c["positions"]):
                rep.err(f, "%s start = %s is outside 0..%d" % (label("control", c, True), fmt(c["start"]), len(c["positions"]) - 1))
    for sec, k in THREE_NUMBERS:
        for r in rows(item, sec):
            if isinstance(r, dict) and k in r and kind_of(r[k]) != "v3":
                rep.err(f, "%s %s must be 3 numbers" % (label(sec, r, isinstance(item[sec], list)), k))
            elif isinstance(r, dict) and k in ("at", "eye") and k in r:
                for i, x in enumerate(r[k]):
                    check_range(rep, f, label(sec, r, isinstance(item[sec], list)), "%s[%d]" % (k, i), x, -20, 20, False)
    # the tables inside a row: missing fields, and keys one letter away from a known one
    inner = {}
    for path in SCHEMA:
        if path.count(".") >= 2 or "[]" in path:
            up, k = path.rsplit(".", 1); inner.setdefault(up, set()).add(k)
    def inside(path, row, where):
        for k in NESTED_REQUIRED.get(path, "").split():
            if k not in row:
                rep.err(f, "%s: %s %s is missing" % (where, path, k))
        if path == "driver.feet[]" and len({"part", "mark"} & set(row)) == 1:
            rep.err(f, "%s: a foot names a part and a mark" % where)
        for k in set(row) - {"name"} if path in inner else ():
            near = hint(k, sorted(inner[path] - set(row))) if k not in inner[path] else ""
            if near:
                rep.err(f, "unknown key '%s' in %s %s%s" % (k, where, path, near))
            elif k not in inner[path]:
                rep.warn(f, "%s: %s has a key '%s' we do not know" % (where, path, k))
        for k, v in row.items():
            for x in [v] if isinstance(v, dict) else v if isinstance(v, list) else []:
                if isinstance(x, dict):
                    inside("%s.%s%s" % (path, k, "" if isinstance(v, dict) else "[]"), x, where)
    for sec, v in item.items():
        for r in (v if isinstance(v, list) else [v]) if sec not in ("tune", "scripts") else []:
            if isinstance(r, dict):
                inside(sec, r, label(sec, r, isinstance(v, list)))
    if "axle" in item and "wheels" not in item:
        rep.err(f, "[[axle]] without [wheels]: an axle's wheels take their figures from that table")
    if "axle" in item:
        lines = len(rows(item, "axle")) - len(rows(item, "bogie"))
        if "tow_eye" not in item and "drawbar" not in item and "track_pair" not in item and lines != 2:
            rep.err(f, "%d axle lines: a machine on axles stands on two, and a [[bogie]] makes two axles one line" % lines)
    if "model" not in item:
        for b in rows(item, "body"):
            if isinstance(b, dict) and "part" in b:
                rep.err(f, "%s part = '%s' and the item has no [model]" % (label("body", b, True), b["part"])); break
    for d in rows(item, "wheel_drive"):
        for i, x in enumerate(d.get("gear_ratios") if isinstance(d, dict) and isinstance(d.get("gear_ratios"), list) else []):
            check_range(rep, f, label("wheel_drive", d, True), "gear_ratios[%d]" % i, x, 0.01, 100, False)
    for v in rows(item, "engine_voice"):
        if isinstance(v, dict) and "block_modes_hz" in v and kind_of(v["block_modes_hz"]) != "v5":
            rep.err(f, "%s block_modes_hz must be 5 numbers" % label("engine_voice", v, True))
    for b in rows(item, "body"):
        if isinstance(b, dict) and "nose" in b and not b.get("hull"):
            rep.err(f, "%s has a nose and is no hull: write hull = true" % label("body", b, True))
    on_panel = set()
    for r in rows(item, "panel"):
        c = r.get("controls") if isinstance(r, dict) else None
        if isinstance(c, list):
            on_panel |= {x for x in c if isinstance(x, str)}
            if not 1 <= len(c) <= 8:
                rep.err(f, "%s controls must be 1 to 8 [[control]] names" % label("panel", r, True))
    if not any(k in item for k in ("seat", "hooks", "s_pins")):
        for c in rows(item, "control"):
            if isinstance(c, dict) and c.get("name") not in on_panel:
                rep.err(f, "%s is on no [[panel]] of a machine with no [[seat]], [hooks] or [s_pins]: nothing could work it" % label("control", c, True))
    if "seat" in item and not any(d in item for d in ("track_pair", "wheel_drive", "road_drive")):
        rep.err(f, "[[seat]] on a machine with no [[track_pair]], [[wheel_drive]] or [[road_drive]]")
    body_of = {a.get("name"): a.get("body") for a in rows(item, "axle") if isinstance(a, dict)}
    for b in rows(item, "bogie"):
        on = {body_of.get(a) for a in b.get("axles", []) if a in body_of} if isinstance(b, dict) and isinstance(b.get("axles"), list) else set()
        if len(on) > 1:
            rep.err(f, "%s axles are not on one body: %s" % (label("bogie", b, True), ", ".join(sorted(map(str, on)))))


def check_shape(rep, folder, f, item):
    """Missing fields, kinds, body shapes, tune entries: all measured in game."""
    coupled = {c.get("body") for c in rows(item, "coupler") if isinstance(c, dict)}
    for b in rows(item, "body"):
        if isinstance(b, dict) and "shape" in b and b.get("name") in coupled:
            rep.err(f, "%s states shape and is the [coupler]'s body: the game gives it its boxes" % label("body", b, True))
    for sec, need in REQUIRED.items():
        is_array = isinstance(item.get(sec), list)
        for r in rows(item, sec):
            for k in need.split() if isinstance(r, dict) else ():
                if sec == "control" and k == "label" and r.get("kind") == "select":
                    continue      # a select shows its positions instead
                if sec == "body" and k == "shape" and r.get("name") in coupled:
                    continue      # the [coupler]'s body takes the game's own boxes
                if k not in r:
                    rep.err(f, "%s %s is missing" % (label(sec, r, is_array), k))
    for sec, kinds in KINDS.items():
        for r in rows(item, sec):
            if isinstance(r, dict) and "kind" in r and r["kind"] not in kinds:
                rep.err(f, "%s kind = '%s': it is one of %s" % (label(sec, r, True), r["kind"], ", ".join(kinds)))
    for k, v in (item.get("tune") or {}).items() if isinstance(item.get("tune"), dict) else ():
        if not (isinstance(v, dict) and all(is_num(v.get(x)) for x in ("value", "min", "max"))):
            rep.err(f, "[tune] %s must be { value = ..., min = ..., max = ... }" % k)
    bodies = {b.get("name") for b in rows(item, "body") if isinstance(b, dict)}
    for b in rows(item, "body"):
        for i, s in enumerate(b.get("shape") if isinstance(b, dict) and isinstance(b.get("shape"), list) else []):
            where = "%s shape[%d]" % (label("body", b, True), i)
            if not isinstance(s, dict) or not any(k in s for k in ("box", "profile", "hopper")):
                rep.err(f, "%s has neither box nor profile: a shape is a box, a profile or a hopper" % where); continue
            for k in ("box", "at"):
                if k in s and not (isinstance(s[k], list) and len(s[k]) == 3 and all(is_num(x) for x in s[k])):
                    rep.err(f, "%s %s must be 3 numbers" % (where, k))
                elif k in s:
                    for n, x in enumerate(s[k]):
                        check_range(rep, f, where, "%s[%d]" % (k, n), x, 0.01 if k == "box" else -20, 20, False)
    model = item.get("model") if isinstance(item.get("model"), dict) else {}
    for i, fr in enumerate(model.get("frames") if isinstance(model.get("frames"), list) else []):
        if isinstance(fr, dict) and "body" not in fr and "tailgate" not in fr:
            rep.err(f, "[model] frames[%d] body is missing" % i)
        if isinstance(fr, dict) and isinstance(fr.get("body"), str) and fr["body"] not in bodies:
            rep.err(f, "[model] frames[%d] body = '%s' names no [[body]]" % (i, fr["body"]))
    joints = {j.get("name"): j for j in rows(item, "joint") if isinstance(j, dict)}
    for s in rows(item, "steer"):
        jn = s.get("joint") if isinstance(s, dict) else None
        if isinstance(jn, str):
            j = joints.get(jn.split(".")[0]); axes = [a.get("name") for a in j.get("axes", []) if isinstance(a, dict)] if j else []
            if not j or "." not in jn or jn.split(".")[1] not in axes:
                rep.err(f, "%s joint = '%s' names no articulation's axis: write '<articulation>.<axis>'" % (label("steer", s, True), jn))
    for r in rows(item, "ram"):
        if isinstance(r, dict):
            jn = r.get("joint"); kind = "articulation" if isinstance(jn, str) and "." in jn else joints.get(jn, {}).get("kind")
            if kind in ("hinge", "articulation") and "rate_deg" not in r and r.get("pump") != "hand":   # hand rams: said above
                rep.err(f, "%s rate_deg is missing" % label("ram", r, True))
            if kind == "slider" and "rate" not in r:      # seen on every slider's ram that loads, not tried without
                rep.warn(f, "%s has no rate: a slider's ram states its speed in m/s" % label("ram", r, True))
            if "ask" in r and "pump" not in r:
                rep.err(f, "%s has an ask and no pump: a ram is asked through the pump it draws on" % label("ram", r, True))
            if ("lever" in r) != ("force" in r) and r.get("pump") not in ("hand", "outlets") and not isinstance(joints.get(r.get("joint")), type(None)) \
                    and joints[r["joint"]].get("kind") == "hinge" and "relief" not in r:
                rep.err(f, "%s has %s: a hinge's ram states force and lever together" % (
                    label("ram", r, True), "lever without force" if "lever" in r else "force without lever"))
    for s in rows(item, "steer"):
        if isinstance(s, dict) and "ask" in s and "engine" not in s:
            rep.err(f, "%s has an ask and no engine: a steer slews off the pump its engine turns" % label("steer", s, True))
        if isinstance(s, dict) and "held" in s and "ask" not in s:
            rep.err(f, "%s is held and has no ask" % label("steer", s, True))
    seat_parts = {s.get("part") for s in rows(item, "seat") if isinstance(s, dict)}
    for s in rows(item, "seat"):
        if isinstance(s, dict) and "part" in s and "spring" not in s:
            rep.err(f, "%s has a part and no spring: the part is the seat the spring slides" % label("seat", s, True))
    for d in rows(item, "driver"):
        if isinstance(d, dict) and "seat" in item and isinstance(d.get("on"), str) and d["on"] not in seat_parts:
            rep.err(f, "%s on = '%s' is not the [[seat]]'s part" % (label("driver", d, True), d["on"]))
    for e in rows(item, "engine"):
        if isinstance(e, dict) and "power" not in e and ("wheel_drive" in item or "hydrostatic_drive" in item):
            rep.err(f, "%s power is missing: a wheel or hydrostatic drive runs off it" % label("engine", e, True))
    if "tow_eye" in item:
        lines = len(rows(item, "axle")) - len(rows(item, "bogie"))
        if lines > 1:
            rep.err(f, "%d axle lines beside [tow_eye]: a trailer stands on one, an [[axle]] or a [[bogie]]'s two" % lines)
        for a in rows(item, "axle"):
            if isinstance(a, dict) and "mount" not in a:
                rep.err(f, "%s has no mount, so it is a strut: beside [tow_eye] write mount = \"tyre\"" % label("axle", a, True))


def hint(word, known):
    near = difflib.get_close_matches(word, known, 1, 0.75)
    return ": did you mean '%s'?" % near[0] if near else ""


def check_names(rep, folder, f, item, rig, parts):
    """Names that lead nowhere, and likely typos. Read from the game's messages."""
    for sec, known in KNOWN_KEYS.items():
        if sec in PLANT or sec == "value":
            continue
        for r in rows(item, sec):
            for k in r if isinstance(r, dict) else ():
                if k in known or k in REFUSED_KEYS.get(sec, ()):
                    continue
                where = label(sec, r, isinstance(item[sec], list))
                if sec in SURE_KEYS and len(k) > 1:
                    rep.err(f, "unknown key '%s' in %s%s" % (k, where, hint(k, known)))
                else:      # our list of this section's keys may be short
                    rep.warn(f, "%s has a key '%s' we do not know%s" % (where, k, hint(k, known)))
    bodies = {b.get("name") for b in rows(item, "body") if isinstance(b, dict)}
    for sec in ("axle", "belt", "intake", "shaker", "jaw", "panel", "recovery", "hitch"):
        for r in rows(item, sec):
            if isinstance(r, dict) and isinstance(r.get("body"), str) and r["body"] not in bodies:
                rep.err(f, "%s body = '%s' names no [[body]]" % (label(sec, r, True), r["body"]))
    for j in rows(item, "joint"):
        for k in ("parent", "child"):
            if isinstance(j, dict) and isinstance(j.get(k), str) and j[k] not in bodies:
                rep.err(f, "%s %s = '%s' names no [[body]]" % (label("joint", j, True), k, j[k]))
    units = {r["name"] for v in item.values() if isinstance(v, (list, dict)) for r in (v if isinstance(v, list) else [v])
             if isinstance(r, dict) and isinstance(r.get("name"), str)}
    kinds = {c.get("name"): c.get("kind") for c in rows(item, "control") if isinstance(c, dict)}
    for sec, v in item.items():
        for r in v if isinstance(v, list) else [v]:
            for k in SIGNAL_FIELDS if isinstance(r, dict) else ():
                s = r.get(k)
                if isinstance(s, str) and re.fullmatch(r"[A-Za-z_]\w*\.\w+", s) and s.split(".")[0] not in units:
                    rep.err(f, "%s %s = '%s' names no unit: a signal is '<unit>.<output>' of a named row" % (label(sec, r, isinstance(v, list)), k, s))
                elif isinstance(s, str) and s.count(".") == 1 and s.split(".")[0] in kinds:
                    outs = ("value", "position") if kinds[s.split(".")[0]] == "select" else ("value",)
                    if s.split(".")[1] not in outs:
                        rep.err(f, "%s %s = '%s' names no output of [[control]] '%s': its outputs are %s" % (
                            label(sec, r, isinstance(v, list)), k, s, s.split(".")[0], ", ".join(outs)))
    # a trailer's axle line stands at its origin
    axles = [a for a in rows(item, "axle") if isinstance(a, dict)]
    w = item.get("wheels") if isinstance(item.get("wheels"), dict) else {}
    if "tow_eye" in item and "bogie" not in item and len(axles) == 1:
        z, y = axles[0].get("z"), axles[0].get("y")
        if is_num(z) and abs(z) > 0.001:
            rep.err(f, "[tow_eye]: the axle line stands at z = %s, and a trailer's origin is on the ground under it (z = 0)" % fmt(z))
        if is_num(y) and is_num(w.get("radius")) and abs(y - w["radius"]) > 0.001:
            rep.err(f, "[tow_eye]: the hubs stand at y = %s, and must be at the tyre radius, %s" % (fmt(y), fmt(w["radius"])))
    # the parts the item's rig names
    model = item.get("model") if isinstance(item.get("model"), dict) else {}
    if parts:
            for key, v in (rig or {}).items():
                for r in v if isinstance(v, list) else []:
                    for k in ("part", "node"):
                        if isinstance(r, dict) and isinstance(r.get(k), str) and r[k] not in parts:
                            rep.err(model.get("rig", "rig"), "[[%s]] %s = '%s' names no part of the model" % (key, k, r[k]))
    # the rig: unknown keys and wheel numbers
    if isinstance(rig, dict):
        rf = model.get("rig", "rig")
        loops = rig.get("loop") if isinstance(rig.get("loop"), dict) else {}
        for name, loop in loops.items():
            for k in loop if isinstance(loop, dict) else ():
                if k not in RIG_KEYS["loop"].split():
                    rep.err(rf, "unknown key '%s' in [loop.%s]%s" % (k, name, hint(k, RIG_KEYS["loop"].split())))
        for table, v in rig.items():
            end = next((e for e in ("_segment", "_support", "_pulley") if table.endswith(e) and table[:-len(e)] in loops), None)
            known = RIG_KEYS.get(end or (table if table == "road_wheel" else None))
            for r in v if known and isinstance(v, list) else []:
                for k in r if isinstance(r, dict) else ():
                    if k not in known.split():
                        rep.err(rf, "unknown key '%s' in [[%s]]%s" % (k, table, hint(k, known.split())))
                if end == "_support" and isinstance(r, dict) and r.get("kind") not in SUPPORT_KINDS:
                    rep.err(rf, "[[%s]] kind = '%s': it is one of %s" % (table, r.get("kind"), ", ".join(SUPPORT_KINDS)))
        if axles and "track_pair" not in item:
            for r in rows(rig, "road_wheel"):
                if isinstance(r, dict) and isinstance(r.get("wheel"), int) and not 0 <= r["wheel"] < 2 * len(axles):
                    rep.err(rf, "[[road_wheel]] part '%s' wheel = %d: the item has %d wheels, 0..%d, the right one first" % (
                        r.get("part"), r["wheel"], 2 * len(axles), 2 * len(axles) - 1))


TOKEN = re.compile(r"""(?P<skip>\s+|--\[(?P<c>=*)\[.*?\](?P=c)\]|--[^\n]*)
  |(?P<str>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`|\[(?P<s>=*)\[.*?\](?P=s)\])
  |(?P<num>0[xXbB][\da-fA-F_]+|(?:\d[\d_]*\.?[\d_]*|\.\d[\d_]*)(?:[eE][+-]?\d+)?)
  |(?P<name>[A-Za-z_]\w*)
  |(?P<op>\.\.\.|\.\.=|\.\.|//=|//|->|::|[=~<>!]=|&&|\|\||[-+*/%^]=|.)""", re.S | re.X)
CLOSES = {")": "(", "]": "[", "}": "{"}


def luau_syntax(src):
    """Finds unbalanced brackets and blocks, open strings and operators from other languages.
    Returns None, or (line, message). It is no full parser: the game's own compiler has the last word."""
    stack, line, prev, prev_kind = [], 1, "", None    # stack: (what, line)
    pending, waiting = [], []                          # ifs before their 'then'; if-expressions before their 'else'
    for m in TOKEN.finditer(src):
        tok, at = m.group(), line; line += tok.count("\n")
        if m.group("skip") is not None:
            continue
        if m.group("op") in ("&&", "||", "!=", "!"):
            return at, "'%s' is not Luau: use %s" % (tok, {"&&": "and", "||": "or", "!=": "~=", "!": "not"}[tok])
        if m.group("op") in ('"', "'", "`"):
            return at, "a string is not closed"
        kind = None
        if tok in ("(", "[", "{"):
            stack.append((tok, at))
        elif tok in CLOSES:
            if not stack or stack[-1][0] != CLOSES[tok]:
                return at, "'%s' closes nothing%s" % (tok, ": '%s' from line %d is still open" % stack[-1] if stack else "")
            stack.pop()
        elif m.group("name"):
            if tok == "if":
                inside = prev_kind == "x" if prev in ("then", "else") else (
                    prev in ("return", "and", "or", "not") or (prev != "" and not re.match(r"[\w\"'`)\]};]|\.\.\.$", prev[-1:] if prev != "..." else "...")))
                pending.append("x" if inside else "s")
                if inside:
                    waiting.append(len(stack))
                else:
                    stack.append(("if", at))
            elif tok == "elseif":
                pending.append("x" if waiting and waiting[-1] == len(stack) else "s")
            elif tok == "then":
                kind = pending.pop() if pending else "s"
            elif tok == "else":
                if waiting and waiting[-1] == len(stack):
                    waiting.pop(); kind = "x"
                else:
                    kind = "s"
            elif tok in ("function", "do", "repeat"):
                stack.append((tok, at))
            elif tok in ("end", "until"):
                want = ("repeat",) if tok == "until" else ("function", "do", "if")
                if not stack or stack[-1][0] not in want:
                    return at, "'%s' closes nothing%s" % (tok, ": '%s' from line %d is still open" % stack[-1] if stack else "")
                stack.pop()
        prev, prev_kind = tok, kind
    if stack:
        return stack[-1][1], "'%s' is never closed" % stack[-1][0]
    return None


def check_scripts(rep, folder, f, item, siblings, seen):
    """What a script needs, without running it. siblings: every item of the mod, since items may share a script."""
    scripts = item.get("scripts") if isinstance(item.get("scripts"), dict) else {}
    row_names = lambda sec, its=(item,): {r.get("name") for it in its for r in rows(it, sec) if isinstance(r, dict)}
    asks = {"lever": "control", "pressed": "control", "worked": "control", "latch": "control", "release": "control",
            "belt": "belt", "ram": "ram", "intake": "intake", "shaker": "shaker", "value": "value"}
    called = set()
    for kind in ("step", "render", "cab"):
        fn = scripts.get(kind)
        if not isinstance(fn, str) or not os.path.isfile(os.path.join(folder, fn)):
            continue
        src = open(os.path.join(folder, fn), encoding="utf-8", errors="replace").read()
        first = fn not in seen; seen.add(fn)     # say each thing once per script
        users = [i for i in siblings if isinstance(i.get("scripts"), dict) and fn in i["scripts"].values()] or [item]
        wrong = luau_syntax(src) if first else None
        if wrong:      # the game compiles scripts as it loads, and refuses the whole mod
            rep.err(fn, "line %d: %s" % wrong)
        src = re.sub(r"--\[\[.*?\]\]", "", src, flags=re.S); src = re.sub(r"--[^\n]*", "", src)
        has = lambda name: re.search(r"^\s*function\s+%s\s*\(|^\s*%s\s*=\s*function" % (name, name), src, re.M)
        if first and not has(kind):
            rep.warn(fn, "has no global function %s(dt): the game would stop this script" % kind)
        for other in ("step", "render", "cab"):
            if first and other != kind and has(other):
                rep.warn(fn, "has a function %s, which belongs in the item's [scripts] %s" % (other, other))
        for call in set(re.findall(r"\bmachine\.(\w+)", src)):
            if first and call not in MACHINE_CALLS:
                rep.warn(fn, "machine.%s is no call we know of%s" % (call, hint(call, sorted(MACHINE_CALLS))))
        for call, name in re.findall(r"\bmachine\.(\w+)\(\s*[\"']([^\"']+)[\"']", src):
            called.add((call, name))
            if first and call in asks and name not in row_names(asks[call], users):
                rep.warn(fn, "machine.%s(\"%s\") names no [[%s]]" % (call, name, asks[call]))
        for name in re.findall(r"\btune\.(\w+)", src):
            if first and not any(name in (i.get("tune") or {}) for i in users):
                rep.warn(fn, "tune.%s is not in the item's [tune]" % name)
    if "step" in scripts:
        for sec in ("belt", "intake", "shaker"):
            for n in row_names(sec):
                if n and not any(c == (sec, n) for c in called):
                    rep.warn(f, "[[%s]] '%s' is never fetched by machine.%s(\"%s\") in a script" % (sec, n, sec, n))


def check_wavs(rep, folder):
    wavs = [fn for fn in sorted(os.listdir(folder)) if fn.lower().endswith(".wav") and os.path.isfile(os.path.join(folder, fn))]
    if len(wavs) > VOICE_FILES_MAX or sum(os.path.getsize(os.path.join(folder, fn)) for fn in wavs) > VOICES_MAX:
        rep.warn("mod.toml", "%d voice files, %.1f MB: an item holds at most %d files and %d MB together" % (
            len(wavs), sum(os.path.getsize(os.path.join(folder, fn)) for fn in wavs) / MB, VOICE_FILES_MAX, VOICES_MAX // MB))
    for fn in wavs:
        check_size(rep, folder, fn, "wav")
        if not 5 <= len(fn.encode("utf-8")) <= 64:
            rep.warn(fn, "voice file names are 5 to 64 bytes")
        try:
            with wave.open(os.path.join(folder, fn)) as w:
                if w.getsampwidth() != 2:
                    rep.err(fn, "only 16-bit PCM .wav is read (this one is %d-bit)" % (8 * w.getsampwidth()))
                if w.getnchannels() != 1:
                    rep.err(fn, "%d channels: a mod's sound is mono" % w.getnchannels())
                hz = w.getframerate()
                if not WAV_HZ[0] <= hz <= WAV_HZ[1]:
                    rep.err(fn, "sample rate %d Hz is outside %d..%d" % (hz, *WAV_HZ))
                elif not WAV_S[0] <= w.getnframes() / hz <= WAV_S[1]:
                    rep.err(fn, "is %.2f s long: %g to %g s" % (w.getnframes() / hz, *WAV_S))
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
    else:
        check_id(rep, "id", mid)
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
    seen, read = set(), []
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
        check_id(rep, "item id", iid)
        if not (PLAIN_NAME.match(ifile) and ifile.endswith(".toml") and ifile not in ("mod.toml", "workshop.toml")):
            rep.err("mod.toml", "[[item]] file '%s' must be a plain .toml file name in the mod's folder" % ifile); continue
        p = os.path.join(folder, ifile)
        if not os.path.isfile(p):
            rep.err("mod.toml", "[[item]] file '%s' is missing" % ifile); continue
        try:
            item = tomllib.load(open(p, "rb"))
        except tomllib.TOMLDecodeError as e:
            rep.err(ifile, "is not valid TOML: %s" % e); continue
        check_size(rep, folder, ifile, "item")
        item = tidy(rep, ifile, item)
        check_item(rep, folder, ifile, item)
        read.append((ifile, item))
    scripts_seen = set()
    for ifile, item in read:
        check_scripts(rep, folder, ifile, item, [i for _, i in read], scripts_seen)
    check_wavs(rep, folder)
    check_size(rep, folder, "mod.toml", "mod.toml")
    if len(items) > 32:
        rep.warn("mod.toml", "%d [[item]] rows: at most 32 %s" % (len(items), GUIDE))
    for d in sorted(os.listdir(folder)):
        if os.path.isdir(os.path.join(folder, d)):
            rep.warn("mod.toml", "the folder holds a subfolder, '%s': a mod is one flat folder %s" % (d, GUIDE))
    total = sum(os.path.getsize(os.path.join(at, fn)) for at, _, fns in os.walk(folder) for fn in fns)
    if total > MOD_MAX:
        rep.err("mod.toml", "the mod is %.0f MB: at most %d MB" % (total / MB, MOD_MAX // MB))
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
        try:
            rep = check_mod(folder)
        except Exception as e:      # one odd file must not stop the other mods from being checked
            rep = Report(os.path.basename(os.path.abspath(folder)))
            rep.err("check_mod.py", "stopped on this mod (%s: %s). Something in it has a shape we did not foresee: "
                                    "please report it, and read the game's log" % (type(e).__name__, e))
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
        print("The game stops at the first error. Fix them all, then reload the mods from the main menu and read dirttown.log.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
