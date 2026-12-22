#!/usr/bin/env python3
"""Start an honest critique sheet for a Dirt Town mod or map: what can be measured, then what only eyes can answer.

Usage: python critique.py <mod folder or map folder> [--phase N] [--append PHASES.md]
  --phase N          the phase that ends (0 brief, 1 boxes, 2 function, 3 shape, 4 details, 5 wear, 6 final)
  --append FILE      write the sheet at the end of FILE. The sheet keeps its numbers, so the next one shows what moved.

It gives no mark and never says "good": it measures, points at what looks wrong, and asks. Answer every question with
a proof (a picture, a line of the log). An answer without one is a guess, and the sheet says so.
"""
import collections, colorsys, datetime, json, math, os, random, re, struct, sys, tomllib, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_mesh, check_mod, check_site

STEP = 0.03            # metres: how close two pieces of a model stand to count as touching
is_num = check_mod.is_num


class Sheet:
    """facts {name: value}, flags [(weight, text)], questions [text]"""
    def __init__(self, title): self.title, self.facts, self.flags, self.asks, self.spots = title, {}, [], [], []
    def fact(self, name, value): self.facts[name] = value
    def flag(self, weight, text): self.flags.append((weight, text))
    def ask(self, text): self.asks.append(text)


# ---------------------------------------------------------------- the model

def triangles(path):
    """[(part, slot, three (x, y, z) in the machine's axes, three (r, g, b))] of a version 2 mesh."""
    data = open(path, "rb").read()
    if data[:4] != b"DIGM" or struct.unpack_from("<I", data, 4)[0] != 2:
        return []
    H, P, R, V = check_mesh.HEAD, check_mesh.PART, check_mesh.PRIM, check_mesh.VERT
    _, _, nparts, nprims, nverts, ninds = H.unpack_from(data)
    off, place, names = H.size, [], []
    for i in range(nparts):
        raw, parent, px, py, pz, *q = P.unpack_from(data, off); off += P.size
        names.append(raw.split(b"\0", 1)[0].decode("utf-8", "replace"))
        if 0 <= parent < i:
            (ox, oy, oz), pq = place[parent]; x, y, z = check_mesh._turn(pq, (px, py, pz))
            place.append(((ox + x, oy + y, oz + z), check_mesh._mul(pq, q)))
        else:
            place.append(((px, py, pz), tuple(q)))
    prims = [R.unpack_from(data, off + k * R.size) for k in range(nprims)]; off += nprims * R.size
    inds = struct.unpack_from("<%dI" % ninds, data, off + nverts * V.size); out = []
    for part, slot, first, count, vfirst in prims:
        (ox, oy, oz), q = place[part]; seen = {}
        for k in range(first, first + count - 2, 3):
            tri = []
            for i in inds[k:k + 3]:
                if i not in seen:
                    v = V.unpack_from(data, off + (vfirst + i) * V.size); x, y, z = check_mesh._turn(q, v[:3])
                    seen[i] = ((ox + x, oy + y, oz + z), v[6:9])
                tri.append(seen[i])
            out.append((names[part], slot, [t[0] for t in tri], [t[1] for t in tri]))
    return out


def area(p):
    u = [p[1][i] - p[0][i] for i in range(3)]; w = [p[2][i] - p[0][i] for i in range(3)]
    return 0.5 * math.sqrt((u[1] * w[2] - u[2] * w[1]) ** 2 + (u[2] * w[0] - u[0] * w[2]) ** 2 + (u[0] * w[1] - u[1] * w[0]) ** 2)


class Joined:
    def __init__(self): self.up = {}
    def root(self, a):
        self.up.setdefault(a, a)
        while self.up[a] != a:
            self.up[a] = self.up[self.up[a]]; a = self.up[a]
        return a
    def join(self, a, b): self.up[self.root(a)] = self.root(b)


def loose_groups(tris):
    """Groups of pieces that touch nothing else: [(area, low corner, high corner, gap to the rest)], the largest first."""
    pieces, key = Joined(), lambda p: tuple(round(x * 2000) for x in p)
    for _, _, p, _ in tris:
        a, b, c = map(key, p); pieces.join(a, b); pieces.join(b, c)
    cells, groups = {}, Joined()
    for _, _, p, _ in tris:                  # lay the surface on a grid: pieces whose cells meet do touch
        me = pieces.root(key(p[0])); s = sorted(range(3), key=lambda i: math.dist(p[(i + 1) % 3], p[(i + 2) % 3]))[2]
        c, a, b = p[s], p[(s + 1) % 3], p[(s + 2) % 3]; base = math.dist(a, b)
        n = max(1, math.ceil(base / STEP)); h = max(1, math.ceil(2 * area(p) / max(base, 1e-9) / STEP))
        for j in range(h + 1):
            t = j / h; m = max(1, math.ceil(n * (1 - t)))
            for i in range(m + 1):
                u = (1 - t) * i / m; q = tuple(a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * t for k in range(3))
                cell = tuple(math.floor(x / STEP) for x in q); was = cells.setdefault(cell, me)
                if was != me: groups.join(was, me)
    near = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) > (0, 0, 0)]
    for (x, y, z), me in cells.items():
        for dx, dy, dz in near:
            o = cells.get((x + dx, y + dy, z + dz))
            if o is not None and o != me: groups.join(o, me)
    size, box, where = collections.Counter(), {}, collections.defaultdict(list)
    for _, _, p, _ in tris:
        g = groups.root(pieces.root(key(p[0]))); size[g] += area(p); lo, hi = box.get(g, (p[0], p[0]))
        box[g] = tuple(min(lo[k], *(v[k] for v in p)) for k in range(3)), tuple(max(hi[k], *(v[k] for v in p)) for k in range(3))
    for c, me in cells.items(): where[groups.root(me)].append(c)
    out = []
    for n, (g, a) in enumerate(size.most_common()):
        gap = 0
        if 0 < n < 7:
            mine = where[g][::max(1, len(where[g]) // 250)]; rest = [c for o, cs in where.items() if o != g for c in cs[::max(1, len(cs) // 4000)]]
            gap = min((math.dist(x, y) for x in mine for y in rest), default=0) * STEP
        out.append((a, *box[g], gap))
    return out


def colour_name(c):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    if v < 0.22: return "black"
    if s < 0.2: return "white" if v > 0.8 else "grey"
    return next((n for top, n in ((15, "red"), (38, "orange"), (68, "yellow"), (165, "green"), (200, "cyan"), (255, "blue"), (290, "purple"), (335, "pink")) if h * 360 < top), "red")


def critique_mod(folder):
    rep = check_mod.check_mod(folder); name = os.path.basename(os.path.abspath(folder)); s = Sheet(name)
    s.fact("checker errors", len(rep.errors)); s.fact("checker warnings", len(rep.warnings))
    for e in rep.errors[:5]: s.flag(100, "the game refuses it: %s" % e)
    try:
        mod = tomllib.load(open(os.path.join(folder, "mod.toml"), "rb"))
    except (OSError, tomllib.TOMLDecodeError):
        return s
    items = [i for i in mod.get("item", []) if isinstance(i, dict) and isinstance(i.get("file"), str) and os.path.isfile(os.path.join(folder, i["file"]))]
    for it in items:
        try:
            t = tomllib.load(open(os.path.join(folder, it["file"]), "rb"))
        except tomllib.TOMLDecodeError:
            continue
        one_item(s, folder, "" if len(items) == 1 else os.path.splitext(it["file"])[0] + ": ", t)
    s.ask("Which job in the game does it do that nothing stock does, and did you do that whole job once, from the station to the last load?")
    s.ask("At 30 m, seen as a black shape from three sides, can a stranger name the machine?")
    s.ask("Beside a photo of the real one: which three parts are missing or out of proportion?")
    s.ask("What moves in the picture but not in the game, and what moves in the game with no pin, ram or hinge to explain it?")
    return s


def one_item(s, folder, pre, t):
    rows, bodies = check_mod.rows, [b for b in check_mod.rows(t, "body") if isinstance(b, dict)]
    mass = sum(b["mass"] for b in bodies if is_num(b.get("mass"))); s.fact(pre + "mass, kg", round(mass))
    boxes = {b.get("name"): len(b.get("shape") or []) for b in bodies}; s.fact(pre + "collision shapes", sum(boxes.values()))
    for b, n in boxes.items():
        if n > 56: s.flag(30, "%sbody '%s' uses %d of the 64 collision shapes" % (pre, b, n))
    s.fact(pre + "things to work", len(rows(t, "control"))); s.fact(pre + "joints and rams", len(rows(t, "joint")) + len(rows(t, "ram")))
    drives = any(k in t for k in ("track_pair", "wheel_drive", "road_drive"))
    if "axle" in t and not rows(t, "lamp"): s.flag(12, pre + "it rolls and has no [[lamp]]")
    if not rows(t, "recovery") and mass > 1500: s.flag(8, pre + "no [[recovery]] point: nobody can pull it out when it sinks or tips")
    if rows(t, "engine") and not rows(t, "engine_voice"): s.flag(12, pre + "its engine has no voice")
    if rows(t, "belt") and not drives and not rows(t, "engine"): s.flag(20, pre + "a belt and no engine: a parked machine falls asleep, and its belt stops with it")
    eye = t.get("tow_eye", {}).get("eye") if isinstance(t.get("tow_eye"), dict) else None
    if isinstance(eye, list) and len(eye) == 3 and eye[2] and mass and len(bodies) == 1 and isinstance(bodies[0].get("center_of_mass"), list):
        share = 100 * bodies[0]["center_of_mass"][2] / eye[2]; s.fact(pre + "load on the tow eye, %", round(share, 1))
        if not 5 <= share <= 25: s.flag(35, "%s%.0f%% of its weight sits on the tow eye: real trailers put 5 to 25%% there, less makes it swing or tip back" % (pre, share))
        s.ask(pre + "Unhitched, what holds its front up? If the answer is the ring on the ground, it needs a stand.")
    mf = t.get("model", {}).get("file") if isinstance(t.get("model"), dict) else None
    if not isinstance(mf, str) or not os.path.isfile(os.path.join(folder, mf)):
        s.flag(40, pre + "no model of its own could be read"); return
    info, _ = check_mesh.read(os.path.join(folder, mf)); s.fact(pre + "model, MiB", round(info["bytes"] / 2 ** 20, 2))
    s.fact(pre + "triangles", info["tris"]); s.fact(pre + "model parts", len(info["parts"]))
    if info["bytes"] > 14 * 2 ** 20: s.flag(30, "%sthe model is %.1f of the 16 MiB allowed" % (pre, info["bytes"] / 2 ** 20))
    tris = triangles(os.path.join(folder, mf))
    if not tris: s.ask(pre + "Its model is packed in a form this tool does not read: look at the shape yourself."); return
    lo, hi = info["low"], info["high"]; s.fact(pre + "size, m", "%.2f x %.2f x %.2f" % tuple(h - l for l, h in zip(lo, hi)))
    # colours: by area
    by, whole, plain, exact = collections.Counter(), 0, 0, set()
    for _, _, p, c in tris:
        a = area(p); whole += a; by[colour_name([sum(x[k] for x in c) / 3 for k in range(3)])] += a
        plain += a * (max(max(x[k] for x in c) - min(x[k] for x in c) for k in range(3)) < 6); exact.update(c)
    top = by.most_common(); share = lambda n: 100 * top[n][1] / whole if n < len(top) else 0
    s.fact(pre + "colours by area", ", ".join("%s %.0f%%" % (n, 100 * a / whole) for n, a in top[:5]))
    s.fact(pre + "different exact colours", len(exact)); s.fact(pre + "surface in one plain tone, %", round(100 * plain / whole))
    if share(0) > 85: s.flag(18, "%s%.0f%% of it is %s: no second colour to read its parts by" % (pre, share(0), top[0][0]))
    if len([1 for i in range(len(top)) if share(i) > 8]) > 4: s.flag(18, pre + "more than four colours fight for attention")
    if plain / whole > 0.95 and len(exact) < 40: s.flag(25, "%sflat paint: %d colours and no shading in the hollows, on the edges or near the ground. It reads as a new toy" % (pre, len(exact)))
    # left and right
    pts = {tuple(round(x * 50) for x in v) for _, _, p, _ in tris for v in p}; side = [v for v in pts if abs(v[0]) > 1]
    twin = lambda v: any((-v[0] + d, v[1] + e, v[2] + f) in pts for d in (-1, 0, 1) for e in (-1, 0, 1) for f in (-1, 0, 1))
    if side and (rows(t, "joint") or rows(t, "engine") or "axle" in t or "track_pair" in t):
        same = 100 * sum(map(twin, side)) / len(side); s.fact(pre + "left mirrors right, %", round(same))
        if same > 97: s.flag(15, "%sleft and right are exact mirrors (%.0f%%): real machines have a tank, a hose or a ladder on one side" % (pre, same))
    # pieces in the air
    if whole < 1500 and len(tris) < 250000:
        loose = [g for g in loose_groups(tris)[1:] if g[3] > 2 * STEP]; s.fact(pre + "pieces that touch nothing", len(loose))
        for a, l, h, gap in loose[:]:       # a wheel a little off its hub is a lesser thing than a plate in the sky
            d = sorted(h[k] - l[k] for k in range(3))
            if d[2] - d[1] < 0.03 * d[2] and d[0] < 0.7 * d[1] and gap < 0.2:
                loose.remove((a, l, h, gap)); s.flag(14, "%sa round piece of %.2f m near x %.1f, z %.1f stands %.0f cm off its hub" % (pre, d[2], (h[0] + l[0]) / 2, (h[2] + l[2]) / 2, gap * 100))
        for a, l, h, gap in loose[:5]:
            s.flag(45 if a > 0.05 else 20, "%sa piece of %.2f x %.2f x %.2f m near x %.1f, y %.1f, z %.1f touches nothing: about %.0f cm of air around it" % (
                pre, *(h[k] - l[k] for k in range(3)), *((h[k] + l[k]) / 2 for k in range(3)), gap * 100))
        if len(loose) > 5: s.flag(20, "%sand %d more pieces in the air" % (pre, len(loose) - 5))
    # what you see against what you hit
    if len(bodies) == 1 and boxes[bodies[0].get("name")]:
        solid = [b for b in bodies[0]["shape"] if isinstance(b, dict) and isinstance(b.get("box"), list) and not b.get("yaw_deg") and not any(k.startswith(("rot", "pitch", "roll", "tilt")) for k in b)]
        if len(solid) == boxes[bodies[0].get("name")]:
            air = tot = 0
            for b in solid:
                (hx, hy, hz), (x, y, z) = b["box"], b.get("at", (0, 0, 0)); v = 8 * hx * hy * hz; tot += v
                if not any(abs(q[0] - x) <= hx + .1 and abs(q[1] - y) <= hy + .1 and abs(q[2] - z) <= hz + .1 for _, _, p, _ in tris for q in [[sum(w[k] for w in p) / 3 for k in range(3)]]): air += v
            seen = sum(area(p) for _, _, p, _ in tris if any(all(abs(sum(w[k] for w in p) / 3 - b.get("at", (0, 0, 0))[k]) <= b["box"][k] + .1 for k in range(3)) for b in solid))
            s.fact(pre + "surface with a collision box behind it, %", round(100 * seen / whole))
            if air > 0.02 * tot: s.flag(35, "%s%.0f%% of the collision volume holds no model: people will bump into nothing" % (pre, 100 * air / tot))
            if seen < 0.6 * whole: s.flag(25, "%sonly %.0f%% of the model has a collision shape behind it: the rest can be walked and driven through" % (pre, 100 * seen / whole))


# ---------------------------------------------------------------- the map

def read_png(path, side=512):
    """The first channel of a PNG, thinned to about `side` columns: (rows, metres kept as a share of the width) or None."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n": return None
    w, h, bits, ctype, _, _, lace = struct.unpack_from(">IIBBBBB", data, 16); chan = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if lace or not chan or bits not in (8, 16): return None
    off, z = 8, []
    while off < len(data):
        n, kind = struct.unpack_from(">I4s", data, off)
        if kind == b"IDAT": z.append(data[off + 8:off + 8 + n])
        off += n + 12
    raw = zlib.decompress(b"".join(z)); bpp = chan * bits // 8; line = w * bpp; prev = bytearray(line); out = []; every = max(1, round(w / side))
    for y in range(h):
        f = raw[y * (line + 1)]; cur = bytearray(raw[y * (line + 1) + 1:(y + 1) * (line + 1)])
        if f == 1:
            for i in range(bpp, line): cur[i] = (cur[i] + cur[i - bpp]) & 255
        elif f == 2:
            cur = bytearray((a + b) & 255 for a, b in zip(cur, prev))
        elif f == 3:
            for i in range(line): cur[i] = (cur[i] + ((cur[i - bpp] if i >= bpp else 0) + prev[i] >> 1)) & 255
        elif f == 4:
            for i in range(line):
                a = cur[i - bpp] if i >= bpp else 0; b = prev[i]; c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = cur
        if y % every == 0:
            out.append([cur[i * bpp] if bits == 8 else cur[i * bpp] << 8 | cur[i * bpp + 1] for i in range(0, w, every)])
    return out, every / w, 2 ** bits - 1


FIT = (0.93, 0.9)       # from here on a region counts as drawn: ellipse, box


def regions(mask, least):
    """Connected areas of a grid of True/False: [(cells, centre x, centre y, shape or "", how well it fits, 0 to 1)]
    The fit is the shared area over the joined area: a region against the ellipse of its own moments, and against its tightest box."""
    H, W = len(mask), len(mask[0]); seen = [bytearray(W) for _ in range(H)]; out = []
    for y0 in range(H):
        for x0 in range(W):
            if not mask[y0][x0] or seen[y0][x0]: continue
            todo, cells = [(x0, y0)], []; seen[y0][x0] = 1
            while todo:
                x, y = todo.pop(); cells.append((x, y))
                for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= a < W and 0 <= b < H and mask[b][a] and not seen[b][a]: seen[b][a] = 1; todo.append((a, b))
            n = len(cells)
            if n < least or any(x in (0, W - 1) or y in (0, H - 1) for x, y in cells): continue
            cx, cy = sum(c[0] for c in cells) / n, sum(c[1] for c in cells) / n
            xx = sum((c[0] - cx) ** 2 for c in cells) / n + 1 / 12; yy = sum((c[1] - cy) ** 2 for c in cells) / n + 1 / 12; xy = sum((c[0] - cx) * (c[1] - cy) for c in cells) / n
            det = max(xx * yy - xy * xy, 1e-9); mid, gap = (xx + yy) / 2, math.sqrt(((xx - yy) / 2) ** 2 + xy * xy); long = math.sqrt((mid + gap) / max(mid - gap, 1e-9))
            inside = sum(((c[0] - cx) ** 2 * yy - 2 * (c[0] - cx) * (c[1] - cy) * xy + (c[1] - cy) ** 2 * xx) / det <= 4 for c in cells); fit = inside / (n + 4 * math.pi * math.sqrt(det) - inside)
            rim = [c for c in cells if not all((c[0] + a, c[1] + b) in seen_set for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))] if (seen_set := set(cells)) else []
            box = 0
            for deg in range(90) if len(rim) < 1500 else range(0, 90, 3):
                ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg)); u = [x * ca + y * sa for x, y in rim]; v = [y * ca - x * sa for x, y in rim]
                box = max(box, n / ((max(u) - min(u) + abs(ca) + abs(sa)) * (max(v) - min(v) + abs(ca) + abs(sa))))
            shape, how = (("a circle" if long < 1.15 else "an ellipse"), fit) if fit >= FIT[0] and fit > box else ("a rectangle", box) if box >= FIT[1] else ("", max(fit, box))
            out.append((n, cx, cy, shape if long < 8 else "", how))
    return sorted(out, reverse=True)


def spacing(points):
    """Mean distance to the nearest neighbour, against the same number thrown at random on the same ground: 1 is chance, under 1 clumps, towards 2 a grid."""
    if len(points) < 20: return None
    size, luck = 24, random.Random(1); cell = lambda p: (int(p[0] // size), int(p[1] // size)); ground = sorted({cell(p) for p in points})

    def nearest(ps):
        grid = collections.defaultdict(list); near = []
        for p in ps: grid[cell(p)].append(p)
        for (gx, gy), some in grid.items():
            around = [q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in grid.get((gx + dx, gy + dy), ())]
            near += [min((math.dist(p, q) for q in around if q is not p), default=size) for p in some]
        return sum(near) / len(near)
    thrown = [((gx + luck.random()) * size, (gy + luck.random()) * size) for gx, gy in (luck.choice(ground) for _ in points)]
    return nearest(points) / max(nearest(thrown), 1e-9)


def rings(points):
    """Circles that many things stand on: [(x, z, radius, how many, how much of the circle)]"""
    votes = collections.defaultdict(set); n = len(points)
    for gap in (1, 2, 4, 7):
        for i in range(n - 2 * gap):
            (ax, ay), (bx, by), (cx, cy) = points[i], points[i + gap], points[i + 2 * gap]; d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
            if abs(d) < 20: continue
            a, b, c = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
            x, y = (a * (by - cy) + b * (cy - ay) + c * (ay - by)) / d, (a * (cx - bx) + b * (ax - cx) + c * (bx - ax)) / d; r = math.dist((x, y), points[i])
            if 8 < r < 250: votes[round(x / 8), round(y / 8), round(r / 8)].add(i)
    out = []
    for (x, y, r), who in sorted(votes.items(), key=lambda v: -len(v[1])):
        if len(who) < 5: break
        x, y, r = x * 8, y * 8, r * 8; on = [p for p in points if abs(math.dist(p, (x, y)) - r) < 0.12 * r + 1]
        turn = len({int(math.atan2(p[1] - y, p[0] - x) * 12 / math.pi) for p in on}) / 24; ring = len(on) / max(1, sum(math.dist(p, (x, y)) < 1.5 * r for p in points))
        if turn > 0.6 and ring > 0.45 and len(on) >= 12 and not any(math.dist((x, y), o[:2]) < 25 for o in out): out.append((x, y, r, len(on), turn))
    return out


def critique_map(folder):
    name = os.path.basename(os.path.abspath(folder)); s = Sheet(name); rep = check_site.check_site(folder)
    s.fact("checker errors", len(rep.errors)); s.fact("checker warnings", len(rep.warnings))
    if rep.errors: s.flag(100, "the game drops %d rows of it, the first: %s" % (len(rep.errors), rep.errors[0]))
    f = os.path.join(folder, name + ".toml")
    try:
        t = tomllib.loads(open(f, "rb").read().decode("utf-8-sig"))
    except (OSError, tomllib.TOMLDecodeError):
        return s
    rec = [r for r in t.get("recipe", []) if isinstance(r, dict)]; of = lambda *k: [r for r in rec if r.get("tool") in k]
    side = t.get("site", {}).get("cells", 4096) * 0.25; s.fact("side, m", side); s.fact("rows", len(rec))
    # the ground
    land = max((r for r in of("heightmap") if isinstance(r.get("file"), str) and os.path.isfile(os.path.join(folder, r["file"]))), key=lambda r: r.get("sx", 0), default=None)
    img = read_png(os.path.join(folder, land["file"])) if land else None; hm = None
    if img and is_num(land.get("sx")) and is_num(land.get("low")) and is_num(land.get("high")):
        px, step, top = img; m = step * land["sx"]; k = (land["high"] - land["low"]) / top; hm = [[land["low"] + v * k for v in row] for row in px]
        x0, z0 = land["at"][0] - land["sx"] / 2, land["at"][1] - land["sz"] / 2; H, W = len(hm), len(hm[0]); slopes = collections.Counter(); flat = [[False] * W for _ in range(H)]
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                dx, dy = (hm[y][x + 1] - hm[y][x - 1]) / (2 * m), (hm[y + 1][x] - hm[y - 1][x]) / (2 * m); g = math.degrees(math.atan(math.hypot(dx, dy)))
                slopes["flat" if g < 1.5 else "easy" if g < 15 else "steep" if g < 35 else "cliff"] += 1; flat[y][x] = g < 0.6
        all_ = sum(slopes.values()); low, high = min(map(min, hm)), max(map(max, hm)); s.fact("relief, m", round(high - low))
        for w, label in (("flat", "ground under 1.5 deg, %"), ("easy", "ground 1.5 to 15 deg, %"), ("steep", "ground 15 to 35 deg, %"), ("cliff", "ground over 35 deg, %")): s.fact(label, round(100 * slopes[w] / all_))
        later = len(of("raise", "smooth", "level", "terrace", "node_extend", "road", "pit", "ramp", "field_move")); s.fact("rows that reshape the ground after the heightmap", later)
        by = " (by the heightmap alone: %d later rows reshape the ground)" % later if later else ""
        if slopes["flat"] + slopes["easy"] < 0.25 * all_: s.flag(25, "a machine can only drive on %.0f%% of the map%s" % (100 * (slopes["flat"] + slopes["easy"]) / all_, by))
        small = [[hm[int(y * H / 48)][int(x * W / 48)] for x in range(48)] for y in range(48)]; mean = sum(map(sum, small)) / 2304; var = sum((v - mean) ** 2 for r in small for v in r)
        for what, turn in (("left and right", lambda y, x: small[y][47 - x]), ("top and bottom", lambda y, x: small[47 - y][x]), ("two halves turned round", lambda y, x: small[47 - y][47 - x])):
            c = sum((small[y][x] - mean) * (turn(y, x) - mean) for y in range(48) for x in range(48)) / max(var, 1e-9)
            if c > 0.75: s.flag(40, "the relief is symmetric, %s (%.0f%% alike)" % (what, 100 * c))
        shapes(s, "a level area", regions(flat, max(20, int(250 / m / m))), m, x0, z0)
        for r in of("machine", "spawn"):
            if is_num(r.get("x")) and is_num(r.get("z")):
                x, y = int((r["x"] - x0) / m), int((r["z"] - z0) / m)
                if 1 < x < W - 2 and 1 < y < H - 2:
                    g = math.degrees(math.atan(math.hypot(hm[y][x + 1] - hm[y][x - 1], hm[y + 1][x] - hm[y - 1][x]) / (2 * m)))
                    if g > 18: s.flag(30, "the %s at %.0f, %.0f stands on a %.0f deg slope%s" % (r.get("name") or r.get("machine"), r["x"], r["z"], g, by))
    for r in of("cover"):
        img = read_png(os.path.join(folder, r["file"]), 341) if isinstance(r.get("file"), str) and os.path.isfile(os.path.join(folder, r["file"])) and is_num(r.get("sx")) else None
        if img:
            px, step, _ = img; m = step * r["sx"]; count = collections.Counter(v for row in px for v in row)
            for v, n in count.most_common(12):
                mat = r["materials"][v - 1] if isinstance(r.get("materials"), list) and 0 < v <= len(r["materials"]) else "no cover"
                shapes(s, "a patch of %s" % mat, regions([[c == v for c in row] for row in px], max(20, int(300 / m / m))), m, r["at"][0] - r["sx"] / 2, r["at"][1] - r["sz"] / 2)
    # things that stand on it
    where = lambda r: (r["x"], r["z"]) if is_num(r.get("x")) and is_num(r.get("z")) else tuple(r["at"][:2]) if isinstance(r.get("at"), list) and len(r["at"]) >= 2 and all(map(is_num, r["at"][:2])) else None
    for kind, rows in (("rocks", of("rock")), ("trees", of("tree", "trees"))):
        pts = [p for p in map(where, rows) if p]
        if not pts: continue
        s.fact(kind + ", rows", len(pts)); even = spacing([p for p, r in ((where(r), r) for r in rows) if p and r["tool"] != "trees"])      # a `trees` row scatters its own
        if even:
            s.fact(kind + ", spacing (1 = chance, 2 = grid)", round(even, 2))
            if even > 1.35: s.flag(30, "the %s stand at even distances (%.2f, where chance gives 1): they read as planted" % (kind, even))
        for x, z, r, n, turn in rings(pts)[:4]: s.flag(50, "%d %s stand on a circle of %.0f m round %.0f, %.0f" % (n, kind, r, x, z))
        twins = collections.Counter(json.dumps(r.get("half") or [r.get("radius"), r.get("count"), r.get("height")]) for r in rows).most_common(1)[0]
        if kind == "rocks" and len(pts) > 20 and twins[1] > 0.15 * len(pts): s.flag(25, "%d of %d rocks have one same size" % (twins[1], len(pts)))
    for r in of("road"):
        pts = [p for p in r.get("points", []) if isinstance(p, list) and len(p) >= 2]; run = best = 0; old = None
        for a, b in zip(pts, pts[1:]):
            way = math.atan2(b[1] - a[1], b[0] - a[0]); d = math.dist(a[:2], b[:2]); run = run + d if old is not None and abs(math.remainder(way - old, 2 * math.pi)) < 0.02 else d; old = way; best = max(best, run)
        if best > 120: s.flag(20, "a road runs dead straight for %.0f m" % best)
    # the player
    tasks, missions = of("task_add"), [r for r in of("mission_set") if r.get("title") or r.get("name")]
    s.fact("missions", len(missions)); s.fact("tasks", len(tasks)); s.fact("machines to drive", len([r for r in of("spawn") if r.get("machine") != "forward_station"]))
    if not tasks: s.flag(40, "no task: a player who opens it has nothing to do")
    kinds = collections.Counter(r.get("kind") for r in tasks); s.fact("kinds of task", ", ".join("%s %d" % k for k in kinds.most_common()) or "none")
    if len(tasks) > 3 and len(kinds) == 1: s.flag(20, "all %d tasks are '%s'" % (len(tasks), next(iter(kinds))))
    if kinds["reach"] > 0.6 * len(tasks) and len(tasks) > 2: s.flag(20, "%d of %d tasks are only 'go there': nothing gets dug or moved" % (kinds["reach"], len(tasks)))
    home = [p for p in map(where, of("spawn")) if p]; far = [min(math.dist(p, h) for h in home) for p in map(where, tasks) if p and home]
    if far:
        s.fact("farthest task from a machine, m", round(max(far)))
        if max(far) > 600: s.flag(15, "a task lies %.0f m from the nearest machine" % max(far))
    if not of("spawn"): s.flag(35, "no spawn row: nobody gets a machine")
    s.ask("Drive the main road once in the cab, station to last task: where did you slow down, get stuck or look for the way?")
    s.ask("Looking at the relief from above: which shape could you draw with a ruler or a compass? Name it, or show the picture that says none.")
    s.ask("What made each big shape (water, ice, digging, dumping)? A shape with no answer is decoration.")
    s.ask("Beside an aerial photo of a real place of this kind: which three things give the map away?")
    return s


def shapes(s, what, found, m, x0, z0):
    """Say which regions are regular enough to have been drawn with a compass or a ruler."""
    for n, cx, cy, shape, fit in found:
        spot = (x0 + cx * m, z0 + cy * m)
        if shape and not any(math.dist(spot, o) < 6 for o in s.spots):
            s.spots.append(spot)
            s.flag(42, "%s of %.0f m2 at %.0f, %.0f is %s (%.0f%% the same)" % (what, n * m * m, x0 + cx * m, z0 + cy * m, shape, 100 * fit))


# ---------------------------------------------------------------- the sheet

def write(s, phase, before):
    day = datetime.date.today().isoformat(); L = ["### Phase %s: critique of %s (%s)" % ("?" if phase is None else phase, s.title, day), "", "**Measured**", ""]
    L += ["| | %snow |" % ("before | " if before else ""), "|---|%s---|" % ("---|" if before else "")]
    for k, v in s.facts.items():
        L.append("| %s | %s%s |" % (k, "%s | " % before.get(k, "") if before else "", "**%s**" % v if before and k in before and before[k] != v else v))
    L += ["", "**What looks wrong**, the worst first", ""]
    alike = collections.OrderedDict()
    for w, t in sorted(s.flags, key=lambda f: -f[0]): alike.setdefault(re.sub(r"[-\d.]+", "#", t), []).append(t)
    for ts in alike.values():
        L += ["- [ ] %s" % t for t in ts[:4]] + (["- [ ] ... and %d more like it" % (len(ts) - 4)] if len(ts) > 4 else [])
    if not s.flags: L.append("- nothing this tool can measure. It measures little: that is no praise.")
    L += ["", "**What only eyes can answer** (each with its proof: a picture, a line of the log)", ""] + ["- %s\n  - answer:\n  - proof:" % a for a in s.asks]
    L += ["", "**About the way I worked**", ""] + ["- %s\n  - " % a for a in (
        "What did I take for granted and never check?", "What did I get wrong, and what did it cost?", "Which earlier remark is still open, and why?",
        "What would I be ashamed to show? That is the next thing to do.")]
    L += ["", "**Next phase:** ", "", "**The question for the player:** ", "", "<!-- critique %s -->" % json.dumps(s.facts), ""]
    return "\n".join(L)


def main(args):
    phase = out = None
    if "--phase" in args: i = args.index("--phase"); phase = args[i + 1]; del args[i:i + 2]
    if "--append" in args: i = args.index("--append"); out = args[i + 1]; del args[i:i + 2]
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__); return 2
    folder = os.path.abspath(args[0]); s = critique_mod(folder) if os.path.isfile(os.path.join(folder, "mod.toml")) else critique_map(folder)
    old = open(out, encoding="utf-8").read() if out and os.path.isfile(out) else ""
    was = re.findall(r"<!-- critique (\{.*\}) -->", old); text = write(s, phase, json.loads(was[-1]) if was else None)
    if out:
        with open(out, "a", encoding="utf-8", newline="\n") as f: f.write(("\n" if old and not old.endswith("\n\n") else "") + text)
        print("added to %s: %d things look wrong, %d questions to answer" % (out, len(s.flags), len(s.asks)))
    else:
        sys.stdout.reconfigure(encoding="utf-8"); print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
