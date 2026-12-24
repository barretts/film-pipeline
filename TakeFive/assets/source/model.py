"""Small parts in centimetres. Each finished asset is one mesh in metres."""

from contextlib import contextmanager
from functools import lru_cache
from math import cos, sin, pi, tau, radians

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


# Shared finishes. Values are sRGB, roughness and metalness.
FINISHES = {
    "brass": ("D6A04B", 0.27, 0.83),
    "gold": ("FFBD4C", 0.16, 0.92),
    "bronze": ("96623D", 0.33, 0.8),
    "steel": ("C6D1D4", 0.22, 0.87),
    "chrome": ("DFE5E3", 0.13, 0.92),
    "pewter": ("677681", 0.33, 0.73),
    "iron": ("343D43", 0.35, 0.68),
    "graphite": ("242930", 0.38, 0.28),
    "ink": ("172632", 0.52, 0),
    "black": ("10151B", 0.46, 0),
    "smoke": ("374454", 0.36, 0),
    "rubber": ("171D25", 0.68, 0),
    "slate": ("526B79", 0.56, 0),
    "screen": ("122739", 0.13, 0.34),
    "mist": ("88A5AA", 0.23, 0.16),
    "gem": ("DAFAFF", 0.1, 0.36),
    "teal": ("1A7975", 0.28, 0.05),
    "jade": ("316454", 0.26, 0),
    "cream": ("F8E7C5", 0.33, 0),
    "porcelain": ("F9F6E9", 0.19, 0),
    "paper": ("FCF2D9", 0.83, 0),
    "vellum": ("EACD99", 0.75, 0),
    "kraft": ("C6874E", 0.75, 0),
    "wax": ("A62332", 0.36, 0),
    "blue": ("254D87", 0.58, 0),
    "sky": ("82C0D4", 0.45, 0.02),
    "coral": ("CD583E", 0.42, 0),
    "amber": ("EBA63D", 0.33, 0),
    "pink": ("D67289", 0.43, 0),
    "plum": ("60243B", 0.48, 0),
    "espresso": ("301B16", 0.14, 0),
    "wine": ("491B2C", 0.17, 0.1),
    "glass": ("BEDFE4", 0.09, 0.02),
    "green glass": ("21443C", 0.14, 0.1),
    "cherry wood": ("934C30", 0.38, 0),
    "walnut": ("6A3B2A", 0.41, 0),
    "oak": ("BD8350", 0.46, 0),
    "ash": ("E7BE84", 0.45, 0),
    "leather": ("965035", 0.48, 0),
    "saddle": ("C2773D", 0.48, 0),
    "oxblood": ("682235", 0.38, 0),
    "suede": ("754B3A", 0.64, 0),
    "forest": ("15504D", 0.63, 0),
    "velvet": ("225D69", 0.66, 0),
    "linen": ("D4BDA0", 0.79, 0),
    "flax": ("F3E6CF", 0.72, 0),
    "ochre": ("D08B29", 0.65, 0),
    "brick": ("A34130", 0.65, 0),
    "sage": ("88A48B", 0.66, 0),
    "stone": ("EFE3CD", 0.32, 0),
    "leaf": ("32774B", 0.54, 0),
    "moss": ("688B40", 0.59, 0),
}


def linear(hexcode):
    def channel(x):
        x = int(x, 16) / 255
        return x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return tuple(channel(hexcode[i : i + 2]) for i in range(0, 6, 2)) + (1,)


@lru_cache(None)
def finish(name):
    hexcode, rough, metal = FINISHES[name]
    rgba = linear(hexcode)
    mat = bpy.data.materials.new("TF · " + name.title())
    mat.diffuse_color = rgba
    mat.roughness, mat.metallic = rough, metal
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if name == "glass":
        bsdf.inputs["Transmission Weight"].default_value = 0.87
        bsdf.inputs["IOR"].default_value = 1.46
    if name in {"cherry wood", "walnut", "oak", "ash", "stone"}:
        coords = nodes.new("ShaderNodeTexCoord")
        coords.location = (-1030, 300)
        scale = nodes.new("ShaderNodeVectorMath")
        scale.location = (-820, 300)
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = (3, 5, 6) if name == "stone" else (2.8, 74, 53)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-590, 300)
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = 3.0
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-340, 300)
        a, b = ramp.color_ramp.elements
        a.position, b.position = 0.26, 0.75
        a.color = tuple(v * (0.81 if name == "stone" else 0.63) for v in rgba[:3]) + (1,)
        b.color = tuple(min(1.0, v * (1.04 if name == "stone" else 1.39)) for v in rgba[:3]) + (1,)
        links.new(coords.outputs["Object"], scale.inputs[0])
        links.new(scale.outputs[0], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    return mat


@lru_cache(None)
def block(size, fillet, segments):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=list(bm.verts))
    if fillet:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(fillet, min(size) * 0.48),
            segments=segments,
            affect="EDGES",
            profile=0.5,
        )
    bm.verts.index_update()
    mesh = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return mesh


class Model:
    """Local axes are X right, Y back, Z up. The front faces negative Y."""

    def __init__(self):
        self.verts, self.faces, self.shaders, self.smooth = [], [], [], []
        self.pose = Matrix.Identity(4)
        self.points = {}
        self.surfaces = {}

    @contextmanager
    def at(self, xyz=(0, 0, 0), rotate=(0, 0, 0), scale=None):
        old = self.pose
        self.pose = old @ Matrix.Translation(xyz) @ Euler(tuple(map(radians, rotate))).to_matrix().to_4x4()
        if scale:
            self.pose = self.pose @ Matrix.Diagonal((*scale, 1))
        try:
            yield
        finally:
            self.pose = old

    def anchor(self, name, xyz):
        self.points[name] = self.pose @ Vector(xyz)

    def surface(self, name, xyz, w, d, clearance=None):
        self.surfaces[name] = (self.pose @ Vector(xyz), w, d, clearance)

    def part(self, material, points, faces, smooth=False):
        offset = len(self.verts)
        self.verts.extend(self.pose @ Vector(v) for v in points)
        for face in faces:
            self.faces.append(tuple(i + offset for i in face))
            self.shaders.append(material)
            self.smooth.append(smooth)

    def box(self, mat, xyz, size, radius=0, segments=3, rotate=(0, 0, 0)):
        with self.at(xyz, rotate):
            self.part(mat, *block(tuple(size), radius, segments))

    def prism(self, mat, xy, z, depth):
        # A closed extrusion of a counterclockwise outline.
        n = len(xy)
        pts = [(x, y, z + side * depth / 2) for side in (-1, 1) for x, y in xy]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        faces += [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        self.part(mat, pts, faces)

    def slab(self, mat, xyz, size, radius, rotate=(0, 0, 0)):
        w, d, h = size
        r = min(radius, w * 0.49, d * 0.49)
        pts = []
        for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for i in range(7):
                a = (j + i / 6) * pi / 2
                pts.append((sx * (w / 2 - r) + r * cos(a), sy * (d / 2 - r) + r * sin(a)))
        with self.at(xyz, rotate):
            self.prism(mat, pts, 0, h)

    def lathe(self, mat, rows, n=40, smooth=True, loop=False):
        """Trace a vertical section from lower cap to upper cap, allowing hollow shapes."""
        pts = [(r * cos(tau * i / n), r * sin(tau * i / n), z) for z, r in rows for i in range(n)]
        sides = [
            (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
            for j in range(len(rows) - 1)
            for i in range(n)
        ]
        if loop:
            k = len(pts) - n
            sides.extend((k + i, k + (i + 1) % n, (i + 1) % n, i) for i in range(n))
            self.part(mat, pts, sides, smooth)
        else:
            self.part(
                mat, pts, sides + [tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))], smooth
            )
            self.smooth[-2:] = [False, False]

    def disk(self, mat, xyz, radius, depth, rotate=(0, 0, 0), n=32):
        with self.at(xyz, rotate):
            self.lathe(mat, [(-depth / 2, radius), (depth / 2, radius)], n)

    def ball(self, mat, xyz, radii, rotate=(0, 0, 0), n=20):
        rx, ry, rz = radii
        with self.at(xyz, rotate):
            rows = [(rz * sin(pi * i / n), rx * cos(pi * i / n)) for i in range(1 - n // 2, n // 2)]
            rows = [(-rz, rx * 0.035), *rows, (rz, rx * 0.035)]
            start = len(self.verts)
            self.lathe(mat, rows, n)
            if ry != rx:
                matrix = self.pose @ Matrix.Diagonal((1, ry / rx, 1, 1)) @ self.pose.inverted()
                self.verts[start:] = [matrix @ v for v in self.verts[start:]]

    def tube(self, mat, path, radius, n=10, closed=False):
        points = [Vector(p) for p in path]
        vertices, faces = [], []
        v = None
        for j, pt in enumerate(points):
            before = points[j - 1] if closed or j else pt
            after = points[(j + 1) % len(points)] if closed or j + 1 < len(points) else pt
            t = (after - before).normalized()
            # Project the previous normal onto each new cross section to keep bends continuous.
            if v is None:
                v = t.orthogonal().normalized()
            v = (v - t.dot(v) * t).normalized()
            b = t.cross(v)
            vertices.extend(pt + radius * (cos(tau * i / n) * v + sin(tau * i / n) * b) for i in range(n))
            if j or closed:
                a = ((j - 1) % len(points)) * n
                faces.extend((a + i, a + (i + 1) % n, j * n + (i + 1) % n, j * n + i) for i in range(n))
        if not closed:
            faces.extend([tuple(reversed(range(n))), tuple(range(len(vertices) - n, len(vertices)))])
        self.part(mat, vertices, faces, True)
        if not closed:
            self.smooth[-2:] = [False, False]

    def hoop(self, mat, xyz, radius, wire, rotate=(0, 0, 0), segments=40):
        with self.at(xyz, rotate):
            self.tube(
                mat,
                [
                    (radius * cos(i * tau / segments), radius * sin(i * tau / segments), 0)
                    for i in range(segments)
                ],
                wire,
                closed=True,
            )

    def rod(self, mat, a, b, radius, n=16):
        self.tube(mat, [a, b], radius, n=n)

    def finish(self, name):
        # Align the lowest vertex, including the bevels, to the drop plane.
        low = Vector(tuple(min(p[i] for p in self.verts) for i in range(3)))
        high = Vector(tuple(max(p[i] for p in self.verts) for i in range(3)))
        base = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(p - base) * 0.01 for p in self.verts], [], self.faces)
        materials = list(dict.fromkeys(self.shaders))
        for key in materials:
            mesh.materials.append(finish(key))
        for face, mat, smooth in zip(mesh.polygons, self.shaders, self.smooth, strict=True):
            face.material_index = materials.index(mat)
            face.use_smooth = smooth
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        for key, point in self.points.items():
            obj["anchor_" + key] = list((point - base) * 0.01)
        for key, (point, w, d, clearance) in self.surfaces.items():
            obj["surface_" + key] = [*((point - base) * 0.01), w * 0.01, d * 0.01]
            if clearance is not None:
                obj["clearance_" + key] = clearance * 0.01
        return obj
