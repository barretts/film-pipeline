"""Append only the required local library meshes and bake actor/prop contacts."""

import math

import bpy
from mathutils import Euler, Vector

from takefive import stage
from takefive.placement import model
from takefive.prop_library import catalog, MOVE_START, MOVE_END


def append_assets(keys):
    """Append data once. Instances share the mesh but have independent transforms."""
    if not keys:
        return {}
    db = catalog()
    wanted = {db.get(k)["name"]: k for k in sorted(keys)}
    with bpy.data.libraries.load(str(db.library), link=False, assets_only=True) as (src,dst):
        missing = set(wanted) - set(src.objects)
        if missing:
            raise ValueError(f"Missing Blender objects: {sorted(missing)}")
        dst.objects = list(wanted)
    templates = {}
    for ob in dst.objects:
        key = ob.get("tf_id") if ob else None
        if key not in keys or ob.type != "MESH" or ob.library or ob.data.library:
            raise ValueError(f"Invalid appended model {key}")
        templates[key] = ob
    return templates


def instance(template, parent, label, scale=(1,1,1)):
    ob = template.copy()
    ob.asset_clear()
    ob.name = label
    ob.parent = parent
    ob.scale = scale
    bpy.context.collection.objects.link(ob)
    for material in ob.data.materials:
        # Same one-sample studio shading as the rest of the editable guide.
        stage.MATERIALS["prop-"+material.name] = material
    return ob


def hinged_lid(variants):
    """Register a matched pair in local space, then rotate its rigid lid about the supplied hinge."""
    import bmesh
    from takefive.prop_library import PAIRS
    for shut, opened in PAIRS:
        if shut not in variants or opened not in variants:
            continue
        closed, body = variants[shut][0], variants[opened][0]
        if "anchor_hinge" not in body or "anchor_hinge" not in closed:
            continue
        pivot = Vector(body["anchor_hinge"])
        origin = Vector(closed["anchor_hinge"])
        # The library builds the stationary base and rigid cover in the same vertex
        # order. The open case also has a ring, which remains on the base.
        moving = set()
        dot = cross = 0.
        for a,b in zip(closed.data.vertices,body.data.vertices):
            x = a.co-origin
            y = b.co-pivot
            if (x-y).length < .00002:
                continue
            moving.add(b.index)
            dot += x.y*y.y + x.z*y.z
            cross += x.y*y.z - x.z*y.y
        if not moving or math.hypot(dot,cross) < 1e-8:
            continue
        if any(len({v in moving for v in face.vertices})>1 for face in body.data.polygons):
            continue  # A rebuilt pair with a different topology still works as two discrete states.
        # Modify only this story instance, never the shared prototype.
        def split(lid):
            mesh = body.data.copy()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bm.verts.index_update()
            remove = [v for v in bm.verts if (v.index in moving)!=lid]
            bmesh.ops.delete(bm,geom=remove,context="VERTS")
            if lid:
                bmesh.ops.translate(bm,verts=list(bm.verts),vec=-pivot)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
            return mesh
        lid = body.copy()
        lid.data = split(True)
        body.data = split(False)
        lid.name = body.name+" / Lid"
        lid.parent = body
        lid.scale = (1,1,1)
        lid.location = pivot
        lid["shut_angle"] = -math.atan2(cross,dot)
        lid["closed_model"] = shut
        lid["radius"] = .9*variants[shut][1]["size"][1]
        del lid["tf_id"]
        bpy.context.collection.objects.link(lid)


def hinge_state(variants,start,end,phase,frame):
    for key,(body,_) in variants.items():
        for lid in body.children:
            if "shut_angle" not in lid:
                continue
            if {start["asset"],end["asset"]}=={lid["closed_model"],key}:
                opening = phase if key==end["asset"] else 1-phase
                lid.rotation_euler.x = lid["shut_angle"]*(1-opening)
                lid.keyframe_insert(data_path="rotation_euler",frame=frame)
                return key, lid
            if key in (start["asset"],end["asset"]):
                lid.rotation_euler.x = 0.
                lid.keyframe_insert(data_path="rotation_euler",frame=frame)
    return None, None


def mount(plan, rooms):
    requested = {p["asset"] for r in plan["sets"].values() for p in r.get("furniture",{}).values()}
    tracks = {}
    for shot in plan["shots"]:
        for name, track in shot.get("objects",{}).items():
            for p in (track["start"],track["end"]):
                key = p["asset"]
                if catalog().get(key)["revision"] != p["revision"]:
                    raise ValueError(f"Replan {name}. The library changed since blocking.")
                requested.add(key)
                tracks.setdefault(name,{})[key] = model(plan["props"][name],key)
    assets = append_assets(requested)
    for name, spec in plan["sets"].items():
        for label, p in spec.get("furniture",{}).items():
            obj = instance(assets[p["asset"]], rooms[name]["root"], name+" / "+label)
            obj.location = p["xyz"]
            obj.rotation_euler.z = math.radians(p["angle"])
            obj["support_id"] = label
    result = {}
    for name,variants in tracks.items():
        root = stage.empty("Prop / "+name)
        root["story_prop"] = name
        children = {}
        for key,item in variants.items():
            child = instance(assets[key],root,name+" / "+key,item["scale"])
            child["revision"] = item["revision"]
            children[key] = (child,item)
        if len(children)>1:
            hinged_lid(children)
        result[name] = root,children
    return result


def mark(pose, room):
    return Vector(pose["xyz"])+Vector((room["offset"],0,0))


def insert_point(track, room, shot):
    from sets import insert_mark
    if shot["placement"] in ("lock","palm","hanging"):
        return insert_mark(shot,room)
    points = [mark(p,room) for p in (track["start"],track["end"]) if p.get("xyz")]
    if not points:
        return insert_mark(shot,room)+Vector((0,0,.25))
    return sum(points,Vector()) / len(points)


def insert_camera(shot, room, props):
    names = [n for n in shot["props"] if n in shot["objects"]]
    tracks = [shot["objects"][n] for n in names]
    targets = [insert_point(track,room,shot) for track in tracks]
    center = sum(targets, Vector()) / len(targets)
    sizes = [model(props[n],t[phase]["asset"])["size"]
             for n,t in zip(names,tracks) for phase in ("start","end")]
    handling = any(t["start"].get("holder") or t["end"].get("holder") for t in tracks)
    span = max(max(d) for d in sizes) + 2*max((c-center).length for c in targets)
    height = max(d[2] for d in sizes)
    distance = max(.35,2.85*span,.61 if handling or shot.get("slide") else 0)
    if shot["placement"] in ("lock","hanging"):
        return center+Vector((-.11,-distance,0)), center+Vector((0,0,-.032))
    center.z += max(height*.40,.062 if handling else 0)
    # A tall foreground item can completely hide a smaller item behind it.
    aligned = len(targets)>1 and any(abs((a-b).x)<abs((a-b).y) for a in targets for b in targets)
    if aligned:
        offset = Vector((.55,-.63,.76)).normalized()
    elif shot.get("overhead") or shot.get("slide"):
        offset = Vector((.21,-.75,.73)).normalized()
    else:
        offset = Vector((.26,-.77,.65)).normalized()
    return center+offset*distance,center


def grip(rig, side):
    side_sign = 1 if side=="L" else -1
    arm = rig.pose.bones["forearm."+side]
    palm = rig.matrix_world @ arm.matrix @ arm.bone.matrix_local.inverted()
    return (palm @ Vector((.010,side_sign*.235,.843))
            + rig.matrix_world.to_quaternion() @ Vector((.052,-side_sign*.047,-.034)))


def pickup_hand(parent, person, side, holder):
    """Detail-shot fingers share the prop's grip. The full body stays out of frame."""
    hand = stage.empty("Grip / "+holder,(0,0,0),parent)
    hand["contact"] = holder
    hand["approach"] = side
    skin = person["skin"]
    def joint(name, a, b, radius):
        stage.bar(name, a, b, radius, skin, hand)
        stage.oval(name+" joint", b, (radius,)*3, skin, hand)
    stage.oval("Palm",(.092*side,-.003,.048),(.054,.041,.026),skin,hand)
    stage.bar("Cuff",(.124*side,-.003,.052),(.42*side,-.055,.112),.046,person["coat"],hand)
    # Forefinger and thumb pinch the ring. The remaining fingers curl up behind them.
    for i in range(4):
        x,y = side*(.026+i*.011),.010+i*.013
        joint("Finger",(.081*side,y-.019,.058),(x,y,.046+i*.004),.009)
        joint("Tip",(x,y,.046+i*.004),(side*.016*i,y-.004,.006+i*.009),.008)
    joint("Thumb",(.082*side,-.025,.041),(.036*side,-.028,.023),.012)
    joint("Thumb tip",(.036*side,-.028,.023),(0,-.009,.007),.010)
    return hand


def grip_anchor(item, side):
    handles = item["anchors"]
    edge = "left" if side=="L" else "right"
    return handles.get("grip", handles.get(edge, [0,0,item["size"][2]*.5]))


def hand_motion(root, pos, rot, item, obj, p, frame, lid=None):
    point = grip_anchor(item,obj["start"].get("hand") or obj["end"].get("hand"))
    if lid is not None:
        turn = Euler((lid.rotation_euler.x-lid["shut_angle"],0,0))
        point = (Vector(item["anchors"]["hinge"]) +
                 turn.to_matrix() @ Vector((0,-lid["radius"],.009)))
    elif obj["interaction"]=="change":
        point = [0,-item["size"][1]*.36,item["size"][2]]
    for hand in root.children:
        if not hand.get("contact"):
            continue
        side = hand["approach"]
        if obj["interaction"]=="handoff":
            away = smooth((p-.45)/.29) if side<0 else 1-smooth((p-.27)/.31)
        elif obj["interaction"]=="place":
            away = smooth((p-MOVE_END)/.17)
        elif obj["interaction"]=="change":
            away = max(1-smooth(p/.24),smooth((p-.62)/.31))
        else:
            away = 1-smooth(p/MOVE_START)
        hand.location = (pos+rot.to_matrix() @ Vector(point)-root.location+
                         Vector((side*.20*away,0,.006+.04*away)))
        hand.keyframe_insert(data_path="location",frame=frame)


def smooth(x):
    x = max(0.,min(1.,x))
    return x*x*(3.-2.*x)


def transform(pose, item, track, shot, room, rigs, resolved):
    from sets import insert_mark
    owner = pose["holder"]
    key = pose["asset"]
    special = shot["placement"] if shot["camera"]["view"]=="insert" else "table"
    parent = pose.get("support")
    if parent in resolved:
        base, rotation = resolved[parent]
        rot = rotation.copy()
        rot.z += math.radians(pose["turn"])
        return base+rotation.to_matrix() @ Vector(pose["local"]),rot
    if not owner and special=="table":
        return mark(pose, room),Euler((0,0,math.radians(pose["angle"])))
    if owner in shot["actors"]:
        contact = grip(rigs[owner],pose["hand"])
    elif special != "table":
        contact = insert_mark(shot,room)
    else:
        contact = insert_point(track,room,shot)
        if track["start"].get("xyz") or track["end"].get("xyz"):
            contact += Vector((0,-.03,.135))
    hanging = special=="hanging" or (owner and special=="table" and not shot.get("overhead") and key in
                ("key","hotel_key","pendant","handbag","suitcase","briefcase","shopping_bag","duffel"))
    rotation = Euler((math.pi/2 if hanging else 0,0,0))
    if hanging and owner in shot["actors"]:
        rotation.z = rigs[owner].rotation_euler.z + math.pi/2
    if special=="lock":
        rotation = Euler((math.pi,0,0))
    offset = Vector(grip_anchor(item,pose.get("hand")))
    if special=="palm":
        offset = Vector((0,.055,-.004))
    return contact - rotation.to_matrix() @ offset,rotation


def animate(tracks, shot, room, rigs, supports, frame, t):
    if not tracks:
        return
    p = t/(shot["frames"]-1)
    phase = smooth((p-MOVE_START)/(MOVE_END-MOVE_START))
    objects = shot.get("objects",{})
    if any(pose["holder"] in shot["actors"] for obj in objects.values()
           for pose in (obj["start"],obj["end"])):
        bpy.context.view_layer.update()
    resolved = {}
    pending = list(objects)
    while pending:
        for name in pending:
            obj = objects[name]
            if not any(s.get("support") in pending for s in (obj["start"],obj["end"])):
                pending.remove(name)
                break
        else:
            raise ValueError(f"{shot['id']} cyclic prop motion")
        root,variants = tracks[name]
        start,end = obj["start"],obj["end"]
        changing = start["asset"]!=end["asset"]
        opened,lid = hinge_state(variants,start,end,phase,frame) if len(variants)>1 else (None,None)
        key = opened or (end["asset"] if phase>=.5 else start["asset"])
        def pose(row):
            return transform(row,variants[row["asset"]][1],obj,shot,room,rigs,resolved)
        a,r1 = pose(start)
        b,r2 = pose(end)
        if changing:
            pos,rot = (a,r1) if key==start["asset"] else (b,r2)
        else:
            pos = a.lerp(b,phase)
            rot = r1.to_quaternion().slerp(r2.to_quaternion(),phase).to_euler()
        if obj["interaction"] in ("handoff","lift","place") and start!=end:
            pos.z += .036*math.sin(math.pi*phase)
        resolved[name] = pos,rot
        if shot["id"] in supports and name in shot["props"] and obj["interaction"] in ("place","lift","change","handoff"):
            hand_motion(supports[shot["id"]][0],pos,rot,variants[key][1],obj,p,frame,lid)
        if shot["id"] in supports and name in shot["props"] and obj["interaction"]=="slide":
            support = supports[shot["id"]][0]
            hand = next((h for h in support.children if h.get("slides_prop")),None)
            if hand:
                hand.location = pos-support.location+Vector((0,.20*smooth((p-.62)/.30),.012))
                hand.keyframe_insert(data_path="location",frame=frame)
        if t not in (0,shot["frames"]-1) and not start["holder"] and start==end and start.get("support") not in objects:
            continue
        root.location,root.rotation_euler = pos,rot
        for attr in ("location","rotation_euler"):
            root.keyframe_insert(data_path=attr,frame=frame,group="Prop blocking")
        if len(variants)>1 and (changing or t in (0,shot["frames"]-1)):
            for variant,(child,_) in variants.items():
                child.location.z = 0 if variant==key else -14
                child.keyframe_insert(data_path="location",frame=frame)
    if t in (0,shot["frames"]-1):
        for name,(root,_) in tracks.items():
            if name not in objects:
                root.location = (0,0,-12)
                root.keyframe_insert(data_path="location",frame=frame,group="Prop blocking")
