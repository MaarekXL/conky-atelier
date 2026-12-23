"""Generate an original, animated glTF fan to exercise the 3D viewport."""
import json
from math import cos, sin, tau
import struct


def fan(path):
    binary = bytearray()
    views, accessors, meshes = [], [], []

    def data(rows, kind):
        start = len(binary)
        for row in rows:
            binary.extend(struct.pack("<" + "f" * len(row), *row))
        view = dict(buffer=0, byteOffset=start, byteLength=len(binary) - start)
        if kind == "VEC3":
            view["target"] = 34962
        views.append(view)
        desc = dict(bufferView=len(views)-1, componentType=5126, count=len(rows), type=kind)
        if kind != "VEC4":
            desc.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
        accessors.append(desc)
        return len(accessors) - 1

    def polar(radius, a, z):
        return radius * cos(a), radius * sin(a), z

    def quad(points, a, b, c, d):
        points.extend((a, b, c, a, c, d))

    def ring(points, inner, outer, depth, z):
        for i in range(96):
            a, b = tau * i / 96, tau * (i+1) / 96
            profile = [(outer, z-depth), (outer, z-.012), (outer-.012, z),
                       (inner+.012, z), (inner, z-.012), (inner, z-depth), (outer, z-depth)]
            for (r, h), (s, k) in zip(profile, profile[1:]):
                quad(points, polar(r,a,h), polar(r,b,h), polar(s,b,k), polar(s,a,k))

    def mesh(*parts):
        meshes.append({"primitives": [dict(attributes={"POSITION": data(points, "VEC3")}, material=m)
                                        for m, points in parts]})

    casing, trim, blades, hub, cap = [], [], [], [], []
    ring(casing, .94, 1.08, .27, .11)
    ring(trim, .97, 1.005, .04, .122)
    ring(trim, 1.033, 1.061, .04, .122)
    mesh((0, casing), (2, trim))
    for blade in range(9):
        def point(u, v):
            angle = tau * blade / 9 + .55 * u * u + .49 * v
            return polar(.24 + .665 * u, angle, .24 * (.5-v) * (.55 + .45*u) + .05*u)
        for i in range(14):
            a, b = i / 14, (i+1) / 14
            quad(blades, point(a,0), point(b,0), point(b,1), point(a,1))
    ring(hub, .05, .295, .32, .16)
    ring(cap, .19, .23, .04, .171)
    ring(cap, .001, .085, .06, .18)
    mesh((1, blades), (0, hub), (2, cap))
    colors = [[.075, .14, .20, 1], [.025, .67, .57, 1], [.92, .57, .15, 1]]
    times = data([(i * 2,) for i in range(5)], "SCALAR")
    rotations = data([(0, 0, sin(i*tau/8), cos(i*tau/8)) for i in range(5)], "VEC4")
    doc = dict(asset={"version": "2.0"}, scene=0, scenes=[{"nodes": [0, 1]}],
               nodes=[dict(name="Frame", mesh=0), dict(name="Rotor", mesh=1)],
               animations=[dict(name="Rotation", samplers=[dict(input=times, output=rotations)],
                                channels=[dict(sampler=0, target=dict(node=1, path="rotation"))])],
               materials=[dict(doubleSided=True, pbrMetallicRoughness=dict(
                   baseColorFactor=color, metallicFactor=.25, roughnessFactor=.42)) for color in colors],
               meshes=meshes, buffers=[{"byteLength": len(binary)}],
               bufferViews=views, accessors=accessors)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    header = struct.pack("<4sIII4s", b"glTF", 2, 28+len(text)+len(binary), len(text), b"JSON")
    path.write_bytes(header + text + struct.pack("<I4s", len(binary), b"BIN\0") + binary)
