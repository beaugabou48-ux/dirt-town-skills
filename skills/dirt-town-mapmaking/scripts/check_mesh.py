#!/usr/bin/env python3
"""Check a Dirt Town mod's .mesh file: the part names, the pivots, the triangles.

Usage: python check_mesh.py <file.mesh> [...]
check_mod.py calls it by itself when both files sit in the same folder.
Only version 2 meshes are read in full. Another version gets its header checked, and the rest is left to the game.
"""
import math
import struct
import sys

HEAD, PART, PRIM, VERT = struct.Struct("<4s5I"), struct.Struct("<32si3f4f"), struct.Struct("<5I"), struct.Struct("<6f4B")
REACH = 20.0  # metres: the furthest a part may stand from its parent, and a vertex from its part


def read(path):
    """Returns (info, errors). info = version, parts [(name, parent)], tris, verts, size."""
    data = open(path, "rb").read()
    info, errs = {"version": None, "parts": [], "tris": 0, "verts": 0, "bytes": len(data), "low": None, "high": None}, []
    if len(data) < HEAD.size or data[:4] != b"DIGM":
        return info, ["is no packed mesh (it does not start with DIGM)"]
    _, ver, nparts, nprims, nverts, ninds = HEAD.unpack_from(data)
    info.update(version=ver, verts=nverts, tris=ninds // 3)
    if ver != 2:
        return info, errs if ver == 4 else ["is mesh version %d: the game reads 2 or 4" % ver]
    want = HEAD.size + nparts * PART.size + nprims * PRIM.size + nverts * VERT.size + ninds * 4
    if want != len(data):
        return info, ["is %d bytes, but its header describes %d: the file is cut or malformed" % (len(data), want)]
    off, names, pivots, quats, parents = HEAD.size, [], [], [], []
    for i in range(nparts):
        raw, parent, px, py, pz, qx, qy, qz, qw = PART.unpack_from(data, off); off += PART.size
        name = raw.split(b"\0", 1)[0].decode("utf-8", "replace")
        if not name:
            errs.append("part %d has no name" % i)
        elif name in names:
            errs.append("part name '%s' is used twice" % name)
        if parent >= i or parent < -1:
            errs.append("part '%s' has a parent that comes after it" % name)
        if math.sqrt(px * px + py * py + pz * pz) > REACH:
            errs.append("part '%s' stands more than 20 m from its parent" % name)
        if abs(math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw) - 1) > 1e-3:
            errs.append("part '%s' has a rotation that is not a unit quaternion" % name)
        names.append(name); pivots.append((px, py, pz)); quats.append((qx, qy, qz, qw)); parents.append(parent)
    prims = [PRIM.unpack_from(data, off + k * PRIM.size) for k in range(nprims)]; off += nprims * PRIM.size
    vbase = off; ibase = off + nverts * VERT.size
    vert = lambda k: VERT.unpack_from(data, vbase + k * VERT.size)
    inds = struct.unpack_from("<%dI" % ninds, data, ibase)
    info["parts"] = list(zip(names, parents))
    # where each part stands in the machine: rotate its pivot by its parents
    place = []
    for i in range(nparts):
        if 0 <= parents[i] < i:
            (ox, oy, oz), q = place[parents[i]]
            x, y, z = _turn(q, pivots[i]); place.append(((ox + x, oy + y, oz + z), _mul(q, quats[i])))
        else:
            place.append((pivots[i], quats[i]))
    far = flipped = whole = badidx = 0
    for part, slot, first, count, vfirst in prims:
        if count % 3:
            whole += 1
        if first + count > ninds or part >= nparts:
            badidx += 1; continue
        tri = inds[first:first + count]
        if tri and vfirst + max(tri) >= nverts:
            badidx += 1; continue
        pts = {k: vert(vfirst + k) for k in set(tri)}
        (ox, oy, oz), q = place[part]
        for v in pts.values():
            if math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) > REACH:
                far += 1
            x, y, z = _turn(q, v[:3]); p = (ox + x, oy + y, oz + z)
            info["low"] = p if info["low"] is None else tuple(map(min, info["low"], p))
            info["high"] = p if info["high"] is None else tuple(map(max, info["high"], p))
        for k in range(0, count - 2, 3):
            a, b, c = pts[tri[k]], pts[tri[k + 1]], pts[tri[k + 2]]
            u = [b[i] - a[i] for i in range(3)]; w = [c[i] - a[i] for i in range(3)]
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            if sum(n[i] * (a[3 + i] + b[3 + i] + c[3 + i]) for i in range(3)) < -1e-9:
                flipped += 1
    if whole: errs.append("%d piece(s) are not whole triangles" % whole)
    if badidx: errs.append("%d piece(s) point outside the file's vertices or parts" % badidx)
    if far: errs.append("%d vertices stand more than 20 m from their part" % far)
    info["flipped"] = flipped
    return info, errs


def _mul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _turn(q, v):
    x, y, z, w = q
    tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = 0
    for p in sys.argv[1:]:
        info, errs = read(p); bad += bool(errs)
        size = "" if info["low"] is None else ", %s m" % " x ".join("%.2f" % (h - l) for l, h in zip(info["low"], info["high"]))
        print("%s: version %s, %d parts, %d triangles, %.2f MiB%s" % (p, info["version"], len(info["parts"]), info["tris"], info["bytes"] / 2 ** 20, size))
        for e in errs: print("  ERROR  " + e)
        if info.get("flipped"): print("  warn   %d triangles face inward" % info["flipped"])
    sys.exit(1 if bad else 0)
