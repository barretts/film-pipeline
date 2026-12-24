"""Fingerprint the actual appended meshes and finishes independently of other assets."""

from array import array
import hashlib
import json


def revision(obj):
    h = hashlib.sha256()

    def feed(value):
        h.update(json.dumps(value, sort_keys=True).encode())

    mesh = obj.data
    for items, attr, width, fmt in (
        (mesh.vertices, "co", 3, "f"),
        (mesh.loops, "vertex_index", 1, "i"),
        (mesh.polygons, "loop_start", 1, "i"),
        (mesh.polygons, "material_index", 1, "i"),
        (mesh.polygons, "use_smooth", 1, "b"),
    ):
        values = array(fmt, [0]) * (len(items) * width)
        items.foreach_get(attr, values)
        h.update(values.tobytes())
    for material in mesh.materials:
        feed(list(material.diffuse_color))
        tree = material.node_tree
        for node in tree.nodes:
            feed([node.bl_idname, getattr(node, "operation", "")])
            for socket in node.inputs:
                if not socket.is_linked and hasattr(socket, "default_value"):
                    value = socket.default_value
                    feed(list(value) if hasattr(value, "__len__") and not isinstance(value, str) else value)
            if hasattr(node, "color_ramp"):
                feed([(e.position, list(e.color)) for e in node.color_ramp.elements])
        feed([(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
              for l in tree.links])
    return h.hexdigest()[:20]


def publish(folder, objects):
    revisions = {key: revision(obj) for key, obj in objects.items()}
    data = dict(library_sha256=hashlib.sha256((folder / "TakeFive.blend").read_bytes()).hexdigest(),
                revisions=revisions)
    (folder / "revisions.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                                           encoding="utf8", newline="\n")
