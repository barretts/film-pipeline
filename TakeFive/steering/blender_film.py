"""Build, keyframe, and CPU-render a whole continuity edit in one Blender scene."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
from takefive import stage
from blender_stage import apply_pose, build_rig, outputs
from sets import build as build_set, build_prop, insert_mark, insert_support
import prop_rig


def unit(v):
    return v.normalized() if v.length > 1.e-7 else Vector((0,-1,0))


def setup_actors(shot, room, previous, distance):
    marks, result = room["marks"], {}
    for index,(name,b) in enumerate(shot["actors"].items()):
        last = previous.get((shot["set"],name))
        action = b["action"]
        seated = action in ("sit","talk_seated","listen_seated") or (
            last and last["seated"] and not b.get("stand") and action in ("talk","listen","lean"))
        fallback = "staff" if seated else ("visitor" if index==0 else "center")
        def locate(key, default):
            if key=="carry":
                return last["position"].copy() if last else marks[default].copy()
            return marks[key].copy()
        start = locate(b["from"],fallback)
        path = [start]
        if b.get("seat"):
            # Resting thigh centre is at .91 - .415 and has radius .095.
            path = [Vector(b["seat"]["xyz"])+Vector((room["offset"],0,-.40))]
        elif action=="enter":
            end = marks[b["to"]] if b["to"] not in ("carry","door","outside") else marks["visitor"]
            path = [marks["outside"], marks["door"], end]
        elif action=="exit":
            if not last and b["from"] in ("door","outside","carry"):
                start = marks["visitor"]
            elif last and b["from"]=="carry":
                start = last["position"]
            path = [start, marks["door"], marks["outside"]]
        elif action in ("walk","walk_away"):
            if action=="walk_away" and b["from"] in ("carry","outside","far"):
                start = marks["door"]
            end = marks[b["to"]] if b["to"]!="carry" else marks["far" if action=="walk_away" else "door"]
            path = [start, end]
        elif b.get("stand"):
            start.z = 0.
            if last and last["seated"]:
                start += Vector((math.sin(last["heading"]),-math.cos(last["heading"]),0))*.56
        elif seated and b["from"]=="carry" and not last:
            path = [marks["staff"]]
        elif action=="open":
            path = [last["position"],marks["door"]] if last else [marks["door"]]
        lens = [(b-a).length for a,b in zip(path,path[1:])]
        result[name] = {"b":b,"path":path,"lengths":lens,"total":sum(lens),"phase":distance.get(name,0.),
                        "seated":bool(seated),"heading":last["heading"] if last else -math.pi/2}
    # Give coincident standing actors distinct floor space when the planner supplied the same idle mark.
    claimed = []
    for a in result.values():
        if a["total"]==0:
            while any((a["path"][0]-p).length < .44 for p in claimed):
                a["path"][0] = a["path"][0]+Vector((.50,0,0))
            claimed.append(a["path"][0])
    for name,a in result.items():
        if seat := a["b"].get("seat"):
            a["heading"] = math.radians(seat["facing"])
            continue
        face = a["b"]["face"]
        if face in result and face!=name:
            target = result[face]["path"][-1]
        elif (shot["set"],face) in previous and face!=name:
            target = previous[(shot["set"],face)]["position"]
        elif a["b"].get("other_mark") and face not in ("front","carry","left","right","door","work"):
            target = marks[a["b"]["other_mark"]]
        elif face=="work" and a["b"]["action"]=="lean" and "microphone" in room["props"]:
            target = room["props"]["microphone"]
        elif face in ("door","work"):
            target = marks[face]+Vector((0,.7,0))
        else:
            angle = {"left":math.pi,"right":0.,"front":-math.pi/2}.get(face,a["heading"])
            target = a["path"][-1]+Vector((math.cos(angle),math.sin(angle),0))
        v = target-a["path"][-1]
        if v.length > .01:
            a["heading"] = math.atan2(v.y,v.x)
    return result


def sample(a, frame):
    b, path = a["b"], a["path"]
    p = min(1., max(0., (frame-b["start_frame"])/(b["end_frame"]-b["start_frame"])))
    if not a["total"]:
        return path[0], a["heading"], a["phase"], 0., p
    dist, passed = a["total"]*p, 0.
    for i,n in enumerate(a["lengths"]):
        if n and (dist <= passed+n+1.e-6 or i==len(a["lengths"])-1):
            tangent = path[i+1]-path[i]
            gait = min(1., 1. if b["moving_at_start"] else p/.085, 1. if b["moving_at_end"] else (1.-p)/.085)
            heading = math.atan2(tangent.y,tangent.x)
            if b.get("turn_at_end") and frame>b["end_frame"]:
                delta = a["heading"]-heading
                heading += math.atan2(math.sin(delta),math.cos(delta))*min(1.,(frame-b["end_frame"])/9.)
            return (path[i].lerp(path[i+1],min(1.,max(0.,(dist-passed)/n))),
                    heading,a["phase"]+dist,gait,p)
        passed += n
    return path[-1],a["heading"],a["phase"]+dist,0.,p


def make_camera(shot, room, actors, props):
    cam = shot["camera"]
    lens_scale = 1.
    if "position" in cam and "target" in cam:
        origin = Vector((room["offset"],0,0))
        pos, target = origin+Vector(cam["position"]), origin+Vector(cam["target"])
        lens = cam.get("lens",37.)
    elif cam.get("coverage"):
        actor = actors[cam["focus"]]
        loc = actor["path"][-1]
        forward = Vector((math.cos(actor["heading"]),math.sin(actor["heading"]),0))
        side = Vector((forward.y,-forward.x,0))
        if side.x<0:
            side = -side
        if actor["seated"] and abs(side.y)>.99 and side.y>0:
            side = -side
        side *= cam["axis"]
        view = cam["coverage"]
        drop = .415 if actor["seated"] else 0.
        target = loc+Vector((0,0,(1.48 if view=="tight" else 1.42)-drop))
        if view=="pair":
            other = actors[cam["partner"]]
            target = (loc+other["path"][-1])*.5+Vector((0,0,1.21-(drop+.415*other["seated"])*.5))
            pos = target+side*4.55+forward*.52+Vector((0,0,.3))
        elif view=="shoulder":
            near = actors[cam["partner"]]["path"][-1]
            pos = near+forward*.40+side*.40+Vector((0,0,1.57-.415*actors[cam["partner"]]["seated"]))
            target += side*.08
        else:
            pos = target+forward*(1.38 if view=="tight" else 1.65)+side*(.54 if view=="tight" else 1.03)+Vector((0,0,.1))
        pos.y = min(pos.y,1.40)
        lens = cam.get("lens",42.)
    elif (cam.get("move")=="still" and cam["view"]=="wide" and len(actors)>1
          and cam["focus"] in actors and actors[cam["focus"]]["b"]["from"]=="far"
          and actors[cam["focus"]]["b"]["to"]=="work"):
        # Frame the entire approach from behind the guest at a fixed angle.
        start = actors[cam["focus"]]["path"][0]
        pos = start+Vector((1.55,-3.05,1.62))
        target = start+Vector((0,1.20,1.10))
        lens = 35.
    elif cam.get("move")=="track" and cam["focus"] in actors:
        subject = actors[cam["focus"]]
        loc = subject["path"][0]
        direction = 1 if subject["path"][-1].x>=loc.x else -1
        wide = cam["view"]=="wide"
        target = loc+Vector((.09*direction,0,1.01 if wide else 1.31))
        pos = target+Vector((.81*direction,-3.18 if wide else -2.18,.14))
        if wide and subject["b"]["from"]=="far" and subject["b"]["to"]=="work":
            pos = target+Vector((.82,-3.08,.54))
            if len(actors)>1:
                # Look past the approaching guest to the clerk across the desk.
                pos = loc+Vector((1.72,-3.05,1.62))
                target = loc+Vector((0,.72,1.1))
        lens = 45. if wide else 55.
        if wide and len(actors)>1 and subject["b"]["from"]=="far":
            lens = 31.
    elif cam.get("include_prop") in room["props"] and cam["focus"] in actors:
        subject = actors[cam["focus"]]
        loc = subject["path"][-1]
        prop = room["props"][cam["include_prop"]]
        eye = loc+Vector((0,0,1.59-(.415 if subject["seated"] else 0.)))
        target = .50*(eye+prop)
        sign_x = -1 if prop.x<=loc.x else 1
        pos = target+Vector((1.70*sign_x,.46,.12))
        lens = 42.
    elif cam["view"]=="insert" and any(n in shot.get("objects",{}) for n in shot.get("props",{})):
        pos,target = prop_rig.insert_camera(shot,room,props)
        lens = 41.
        # A large pair of products can put the overhead camera above the ceiling.
        # Move toward the target and widen the lens by the same proportion.
        ray = pos-target
        for i,lo,hi in ((0,room["offset"]-5.6,room["offset"]+5.6),
                        (1,-6.25,1.42),(2,.10,4.4 if room["kit"]=="reception" else 3.4)):
            if lo <= target[i] <= hi and not lo <= pos[i] <= hi:
                limit = lo if pos[i]<lo else hi
                lens_scale = min(lens_scale,(limit-target[i])/ray[i])
        pos = target+ray*lens_scale
    elif cam["view"]=="insert" and shot.get("props"):
        flat = shot["placement"] in ("table","palm")
        target = insert_mark(shot,room)+Vector((0,-.064,0) if flat else (0,0,-.061))
        pos = target+Vector((.13,-.39,.34) if flat else (-.11,-.51,.035))
        lens = 41.
        if shot.get("slide"):
            pos = target+Vector((.14,-.48,.45))
    elif cam["focus"] in ("door","work") and cam["view"]=="insert":
        target = room["marks"][cam["focus"]]+Vector((0,.60,1.36 if cam["focus"]=="door" else 1.02))
        pos = target+Vector((-.29*room["sign"],-2.16,.14))
        lens = 57.
    elif cam["view"]=="wide" and actors and all(a["b"].get("seat") for a in actors.values()):
        points = [a["path"][0] for a in actors.values()]
        target = sum(points,Vector())/len(points)
        target.z = .84
        # Look across the dining axis. Keep both seats and the table in portrait.
        along_y = abs(points[-1].y-points[0].y)>abs(points[-1].x-points[0].x)
        distance = max(4.25,4.*max((p-target).xy.length for p in points)+2.25)
        # Stay in front of the reverse wall and shelving while preserving the field of view.
        available = target.x-room["offset"]+5.6 if along_y else target.y+6.25
        lens_scale = min(1.,available/distance)
        distance *= lens_scale
        pos = target+Vector((-distance,-.43,.50) if along_y else (.43,-distance,.50))
        lens = 35.
    elif cam["view"]=="wide" or cam["focus"] not in actors:
        pos, target = Vector((room["offset"]+.71,-6.02,1.57)),Vector((room["offset"],.32,1.06))
        lens = 36.
    else:
        a = actors[cam["focus"]]
        loc,heading,*_ = sample(a,shot["frames"]//2)
        close = cam["view"] in ("close","insert")
        target = loc+Vector((0,0,(1.55 if close else 1.22)-(.415 if a["seated"] else 0)))
        look = Vector((math.cos(heading),math.sin(heading),0))
        side = Vector((look.y,-look.x,0))
        if side.y>.0001 or (abs(side.y)<.0001 and side.x<0):
            side = -side
        dist = 1.60 if close else 2.85
        angle = cam.get("side")
        aim = unit(look+angle*side) if angle is not None else unit(.55*look+.95*side)
        pos = target+aim*dist+Vector((0,0,.05 if close else .14))
        # Keep a reverse camera inside the back wall.
        pos.y = min(pos.y,1.39)
        lens = 56. if close else 44.
    lens = cam.get("lens",lens)*lens_scale
    camera = stage.camera(shot["id"]+" / "+cam["view"], pos, target, lens)
    d = (target-pos).length
    return camera, (max(.08,d-1.4),d+2.7)


def bake(plan, dest):
    if plan.get("world"):
        from production_blender import bake as perform
        return perform(plan,dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # The factory reset also removes data blocks from an earlier episode in this process.
    stage.MESHES.clear()
    stage.MATERIALS.clear()
    scene = bpy.context.scene
    scene.render.resolution_x,scene.render.resolution_y = plan["width"],plan["height"]
    scene.render.resolution_percentage,scene.render.fps = 100,plan["fps"]
    rooms = {k:build_set(k,v,i*25.) for i,(k,v) in enumerate(plan["sets"].items())}
    rigs = {k:build_rig(k,v) for k,v in plan["cast"].items()}
    tracks = prop_rig.mount(plan,rooms)
    props = {k:build_prop(k,v) for k,v in plan.get("props",{}).items() if k not in tracks}
    supports = {s["id"]:insert_support(s,rooms[s["set"]],plan["cast"]) for s in plan["shots"]
                if s.get("props") and s["camera"]["view"]=="insert" and (s["placement"] in ("lock","palm") or s.get("hands"))}
    levels = json.loads((dest/"levels.json").read_text()) if (dest/"levels.json").is_file() else {}
    mouths, smiles = {}, {}
    smiling = {name for shot in plan["shots"] for name,b in shot["actors"].items() if "smile" in b}
    if levels or smiling:
        for name,rig in rigs.items():
            mouth = next(o for o in rig.children if o.name.startswith(name+" / Mouth"))
            mouth.shape_key_add(name="Rest")
            if name in smiling:
                smile = mouth.shape_key_add(name="Smile")
                for point in smile.data:
                    corner = (point.co.y/.024)**2
                    point.co.y *= 1.55
                    point.co.z += .019*corner-.003
                    point.co.x -= .004*corner
                smiles[name] = smile
            opened = mouth.shape_key_add(name="Speech")
            for point in opened.data:
                point.co.z = 1.593+(point.co.z-1.601)*3.5
            mouths[name] = opened
    for index,rig in enumerate(rigs.values(),1):
        for child in rig.children:
            child.pass_index = index
    remap = outputs(scene,dest,1.,9.,len(rigs))
    previous, distance, cameras, door_states = {},{},[],{}
    first = 0
    for shot in plan["shots"]:
        room = rooms[shot["set"]]
        door_id = plan["sets"][shot["set"]].get("door_id",shot["set"])
        initial_door = door_states.get(door_id,0.)
        actors = setup_actors(shot,room,previous,distance)
        for name,(support,mark) in supports.items():
            support.location = mark if name==shot["id"] else (0,0,-8)
            for frame in (first,first+shot["frames"]-1):
                support.keyframe_insert(data_path="location",frame=frame)
        if levels:
            for name,shape in mouths.items():
                performs = any(line["mode"]=="onscreen" and line["speaker"]==name for line in shot["dialogue"])
                for frame,value in enumerate(levels[shot["id"]]):
                    shape.value = value if performs else 0.
                    shape.keyframe_insert(data_path="value",frame=first+frame)
        for name,shape in smiles.items():
            at = shot["actors"].get(name,{}).get("smile")
            last = shot["frames"]-1
            for frame in sorted({0,last,at or 0,min(last,(at or 0)+9)}):
                shape.value = float(at is not None and (at==0 or frame>at))
                shape.keyframe_insert(data_path="value",frame=first+frame)
        camera, depths = make_camera(shot,room,actors,plan.get("props",{}))
        origin = camera.location.copy()
        cam = shot["camera"]
        move = cam.get("move","still")
        cameras.append(camera)
        marker = scene.timeline_markers.new(shot["id"]+" / "+shot["set"],frame=first)
        marker.camera = camera
        for name,val in zip(("From Min","From Max"),depths):
            remap.inputs[name].default_value = val
            remap.inputs[name].keyframe_insert(data_path="default_value",frame=first)
            remap.inputs[name].keyframe_insert(data_path="default_value",frame=first+shot["frames"]-1)
        for t in range(shot["frames"]):
            f, door = first+t, initial_door*max(0.,1.-t/(scene.render.fps*.8))
            if move!="still":
                p = t/(shot["frames"]-1)
                if move=="track":
                    focus = actors[cam["focus"]]
                    delta = sample(focus,t)[0]-focus["path"][0]
                    delta.x *= .92
                else:
                    # Keep the accumulated walk distances for the next shot.
                    travel = {"push":.24,"pull":-.24,"left":-.14,"right":.14}[move]
                    axis = (0,0,-1) if move in ("push","pull") else (1,0,0)
                    delta = camera.rotation_euler.to_quaternion() @ Vector(axis) * (travel*p*p*(3-2*p))
                camera.location = origin+delta
                camera.keyframe_insert(data_path="location",frame=f,group="Camera move")
            for name,rig in rigs.items():
                if name not in actors:
                    if t in (0,shot["frames"]-1):
                        rig.location = (room["offset"]+14,8,-5)
                        rig.keyframe_insert(data_path="location",frame=f,group="Blocking")
                    continue
                a = actors[name]
                point,heading,phase,gait,p = sample(a,t)
                gestures = {}
                for key in a["b"]["poses"]:
                    away = max(0,key["frame"]-t,t-key["frame"]-key.get("hold_frames",0))
                    rate = max(0.,1.-away/min(24.,shot["frames"]*.25))
                    strength = rate*rate*(3.-2.*rate)*key["weight"]
                    gestures[key["pose"]] = max(gestures.get(key["pose"],0.),strength)
                if a["b"].get("typing"):
                    gestures["typing"] = t+1
                if "prop_hand" in a["b"] and shot.get("objects"):
                    gestures["grip"] = 1.
                apply_pose(rig,point.copy(),heading,phase,gait,seated=a["seated"],gesture=gestures,
                           hand=a["b"].get("prop_hand","R"))
                for attr in ("location","rotation_euler"):
                    rig.keyframe_insert(data_path=attr,frame=f,group="Blocking")
                for pb in rig.pose.bones:
                    pb.keyframe_insert(data_path="rotation_quaternion",frame=f,group=pb.name)
                action = a["b"]["action"]
                if action in ("enter","exit","open") and not room["exterior"]:
                    if action=="enter":
                        opening = min(1.,max(0.,(t+1)/max(1.,.18*shot["frames"])),(1.-p)/.24)
                    else:
                        opening = min(1.,max(0.,(p-.27)/.35))
                    door = max(door,opening)
                if t==shot["frames"]-1:
                    previous[(shot["set"],name)] = {"position":point.copy(),"heading":heading,"seated":a["seated"]}
                    distance[name] = phase
            prop_rig.animate(tracks,shot,room,rigs,supports,f,t)
            for name,prop in props.items():
                prop["story_prop"] = name
                owner = shot.get("props",{}).get(name)
                prop.rotation_euler = (0,0,0)
                if owner is None:
                    if t not in (0,shot["frames"]-1):
                        continue
                    prop.location = (0,0,-8)
                elif owner in actors:
                    bpy.context.view_layer.update()
                    rig = rigs[owner]
                    hand = actors[owner]["b"].get("prop_hand","R")
                    side = 1 if hand=="L" else -1
                    arm = rig.pose.bones["forearm."+hand]
                    palm = rig.matrix_world @ arm.matrix @ arm.bone.matrix_local.inverted()
                    # The grip follows the wrist, while gravity keeps the
                    # object below the fingers as the wrist turns over.
                    prop.location = (palm @ Vector((.010,side*.235,.843))
                                     + rig.matrix_world.to_quaternion() @ Vector((.052,-side*.047,-.034)))
                else:
                    prop.location = insert_mark(shot,room)
                    if shot["placement"] in ("table","palm"):
                        prop.rotation_euler.x = -math.pi/2
                        if shot.get("slide"):
                            progress = min(1.,max(0.,(t/(shot["frames"]-1)-.12)/.67))
                            travel = .18*progress*progress*(3-2*progress)
                            prop.location.y += .11-travel
                            if shot.get("hands"):
                                hand = next(h for h in supports[shot["id"]][0].children if h.get("slides_prop"))
                                hand.location.y = .11-travel+.30*max(0.,progress-.67)
                                hand.keyframe_insert(data_path="location",frame=f)
                    else:
                        prop.rotation_euler.y = .12*math.sin(t*.22)*math.exp(-t*.018)
                for attr in ("location","rotation_euler"):
                    prop.keyframe_insert(data_path=attr,frame=f,group="Prop blocking")
            sign = room["sign"] if room["exterior"] else -room["sign"]
            room["hinge"].rotation_euler.z = sign*math.radians(88)*door
            room["hinge"].keyframe_insert(data_path="rotation_euler",frame=f)
        door_states[door_id] = door
        for name,b in shot["actors"].items():
            for k in b["poses"]:
                scene.timeline_markers.new(f"{name} / {k['pose']}",frame=first+k["frame"])
        for line in shot.get("dialogue",[]):
            scene.timeline_markers.new(f"{line['id']} / {line['speaker']}",frame=first+line["frame"])
        first += shot["frames"]
    scene.frame_start, scene.frame_end = 0,first-1
    scene.camera = cameras[0]
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = "LINEAR"
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    # Keep the exported scene movable. Blender resolves these against the saved .blend.
    scene.render.filepath = "//clay/frame-"
    for node in scene.compositing_node_group.nodes:
        if node.type=="OUTPUT_FILE":
            node.directory = "//"+node["steering_pass"]+"/"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.overlay.show_overlays = False
    return scene


def projected_walls(landmarks,project):
    """Screen bounds of set features in the camera frustum, before actor occlusion."""
    bounds = {}
    for label,obj in landmarks:
        if obj.hide_render:
            continue
        corners = [project(obj.matrix_world @ Vector(p)) for p in obj.bound_box]
        if min(c[2] for c in corners)<=0:
            continue
        xs,ys,_ = zip(*corners)
        left,right = max(0,min(xs)),min(1,max(xs))
        bottom,top = max(0,min(ys)),min(1,max(ys))
        if right<=left or top<=bottom:
            continue
        old = bounds.get(label,[1,0,1,0])
        bounds[label] = [min(old[0],left),max(old[1],right),min(old[2],bottom),max(old[3],top)]
    return bounds


def visible_props(scene,camera,shot,project):
    """Use the actual camera and occluders, including for props outside the current action."""
    eye=camera.matrix_world.translation
    graph=bpy.context.evaluated_depsgraph_get()
    items={}
    for root in scene.objects:
        name=root.get("story_prop")
        if not name or name not in shot["physical"]["before"]["holders"] or root.hide_render:
            continue
        sx,sy,sz=root.get("story_size",(.05,.05,.04))
        samples=[root.matrix_world@Vector((sx*x,sy*y,sz*.55))
                 for x,y in ((0,0),(-.4,-.4),(-.4,.4),(.4,.4),(.4,-.4))]
        visible=[]
        for point in samples:
            x,y,z=project(point)
            if z<=0 or not (0<x<1 and 0<y<1):
                continue
            ray=point-eye
            hit,_,_,_,front,_=scene.ray_cast(graph,eye,ray.normalized(),distance=ray.length)
            if hit and front and not front.hide_render:
                parent=front
                while parent and parent!=root:
                    parent=parent.parent
                if not parent:
                    continue
            visible.append([x,y,z])
        if len(visible)>=2:
            items[name]=[round(sum(k)/len(visible),4) for k in zip(*visible)]
    return items


def insert_obstructions(scene,camera,objects,people):
    """Trace camera rays to the staged props at the current animation frame."""
    from rooms import blocks_insert
    graph=bpy.context.evaluated_depsgraph_get()
    eye=camera.matrix_world.translation.copy()
    hidden={}
    for ob in scene.objects:
        key=ob.get("story_prop")
        if key not in objects:
            continue
        aim=ob.matrix_world.translation+Vector((0,0,.02))
        ray=aim-eye
        hit,_,_,_,front,_=scene.ray_cast(graph,eye,ray.normalized(),distance=ray.length)
        if hit and blocks_insert(front,people):
            hidden[key]=front.name
    return hidden


def measure_composition(scene, camera, shot, first):
    """Project actual animated rig points, including the listener and moving props."""
    samples = []
    prefix = shot["set"]+" / "
    landmarks = []
    for obj in scene.objects:
        if obj.get("landmark") and shot.get("physical"):
            landmarks.append((obj["landmark"],obj))
        if obj.name.startswith(prefix) and not obj.hide_render:
            label = obj.name[len(prefix):].split(".")[0]
            if label in {"Window","Night window","Daylight window","Reverse shelving","Reverse paneling",
                         "Teal key wall","Glass entry","Cupboard"}:
                landmarks.append((label,obj))
    for t in (0,shot["frames"]//2,shot["frames"]-1):
        scene.frame_set(first+t)
        def project(point):
            v = world_to_camera_view(scene,camera,point)
            return [round(float(c),4) for c in v]
        people = {}
        for name in shot["actors"]:
            rig = bpy.data.objects[name]
            head = rig.pose.bones["head"]
            # Measure from the animated head basis, including its turns toward a partner.
            origin = rig.matrix_world @ ((head.head+head.tail)*.5)
            forward = (rig.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()).to_3x3() @ Vector((1,0,0))
            sight = camera.matrix_world.translation-origin
            yaw = math.atan2(sight.y,sight.x)-math.atan2(forward.y,forward.x)
            people[name] = {"face":project(origin),"look":project(origin+forward*.25),
                            "yaw_deg":round(math.degrees(math.atan2(math.sin(yaw),math.cos(yaw))),2),
                            "mark":[round(c,3) for c in rig.matrix_world.translation],
                            "top":project(rig.matrix_world @ head.tail),
                            "shoulders":[project(rig.matrix_world @ rig.pose.bones["upper_arm."+arm].head)
                                         for arm in ("L","R")]}
            if shot.get("physical",{}).get("op")=="say":
                people[name]["wrists"]=[project(rig.matrix_world @ rig.pose.bones["forearm."+arm].tail)
                                         for arm in ("L","R")]
        objects = {o["story_prop"]:project(o.matrix_world.translation) for o in scene.objects
                   if o.get("story_prop") in shot["props"] or o.get("story_prop") in shot.get("objects",{})}
        frame = dict(frame=t,people=people,objects=objects,walls=projected_walls(landmarks,project),
                     camera=[round(c,5) for row in camera.matrix_world for c in row]+[round(camera.data.lens,4)])
        if shot.get("physical"):
            # Camera-local +Z points back toward the viewer. Positive pitch looks down.
            z=camera.matrix_world.to_3x3().col[2].normalized()
            frame["tilt_deg"]=round(math.degrees(math.atan2(z.z,math.hypot(z.x,z.y))),2)
            frame["azimuth_deg"]=round(math.degrees(math.atan2(z.y,z.x)),2)
            frame["visible_props"]=visible_props(scene,camera,shot,project)
            frame["prop_heights"]={}
            for root in scene.objects:
                lid=root.get("story_lid")
                if lid in objects and root.parent:
                    # Measure both ends of the base at hinge height even while the cover is
                    # moving. This also follows a manually rotated prop or reverse camera.
                    back=root.matrix_world.translation
                    center=root.parent.matrix_world@Vector((0,0,root.location.z))
                    frame.setdefault("hinges",{})[lid]=dict(back=project(back),front=project(2*center-back))
                key=root.get("story_prop")
                # A resting prop can stay in a shot after attention moves to a different object.
                if "story_size" not in root or (key not in objects and key not in frame["visible_props"]):
                    continue
                clip=shot["physical"]
                if clip["op"]=="take" and key==clip["item"]:
                    # Distance to the actual box of the prop, not its center. A hand behind
                    # a large object can project onto it before making physical contact.
                    side="L" if key in clip["before"].get("opened",{}) else "R"
                    rig=bpy.data.objects[clip["actor"]]
                    wrist=rig.matrix_world@rig.pose.bones["forearm."+side].tail
                    q=root.matrix_world.inverted_safe()@wrist
                    w,d,h=root["story_size"]
                    gap=Vector((max(0.,abs(q.x)-w/2),max(0.,abs(q.y)-d/2),max(0.,q.z-h,-q.z)))
                    frame["pickup"]=dict(hand=side,wrist=project(wrist),
                                         gap_m=round((root.matrix_world.to_3x3()@gap).length,4))
                base=project(root.matrix_world.translation)
                top=project(root.matrix_world@Vector((0,0,root["story_size"][2])))
                frame["prop_heights"][key]=round(abs(top[1]-base[1]),4)
                # Base-to-top height alone measures only the thickness of a letter
                # or a card. Project the oriented box with this exact lens and pose.
                if shot["camera"]["view"]=="insert" and key in objects:
                    w,d,h=root["story_size"]
                    corners=[project(root.matrix_world@Vector((x,y,z)))
                             for x in (-w/2,w/2) for y in (-d/2,d/2) for z in (0,h)]
                    xs,ys,depths=zip(*corners)
                    if min(depths)>0:
                        frame.setdefault("prop_bounds",{})[key]=[min(xs),max(xs),min(ys),max(ys)]
        if shot.get("physical") and shot["camera"]["view"]=="insert":
            frame["obstructions"]=insert_obstructions(scene,camera,objects,people)
            # The gesture can peak before or after the middle image. Keep the usual
            # three projections for review, but also check the exact action marker.
            contact=round(shot["physical"]["contact"]*(shot["frames"]-1))
            if t==shot["frames"]//2 and contact not in (0,t,shot["frames"]-1):
                scene.frame_set(first+contact)
                frame["contact_frame"]=contact
                frame["contact_obstructions"]=insert_obstructions(scene,camera,objects,people)
        samples.append(frame)
    return samples


def main():
    planfile, destination, mode, *flags = sys.argv[sys.argv.index("--")+1:]
    plan,dest = json.loads(Path(planfile).read_text(encoding="utf-8")),Path(destination).resolve()
    scene = bake(plan,dest) if mode=="build" else bpy.context.scene
    if scene.render.engine!="CYCLES" or scene.cycles.device!="CPU" or scene.render.compositor_device!="CPU":
        raise ValueError("The steering draft requires CPU Cycles and CPU compositing")
    cuts = sorted((m for m in scene.timeline_markers if m.camera), key=lambda m:m.frame)
    if len(cuts)!=len(plan["shots"]) or scene.frame_start!=0:
        raise ValueError("The number of bound camera cuts must match the plan and start at frame 0")
    first, timeline = 0,{}
    for cut,s in zip(cuts,plan["shots"]):
        if cut.frame!=first:
            raise ValueError(f"{s['id']}: the plan places the cut on frame {first}, the scene has it on {cut.frame}")
        timeline[s["id"]] = {"start":first,"end":first+s["frames"]-1,"actors":list(s["actors"]),
                             "camera":cut.camera.name,"set":s["set"],"script":s["script"]}
        if "dialogue" in s or s["camera"].get("coverage") or s.get("slide"):
            timeline[s["id"]]["projection"] = measure_composition(scene,cut.camera,s,first)
        first += s["frames"]
    if "preflight" in flags:
        from rooms import framing_error
        for shot in plan["shots"]:
            cam = shot["camera"]
            if (cam.get("coverage") or (shot.get("props") and cam["view"]=="insert")) and framing_error(
                    shot,timeline[shot["id"]]["projection"]):
                (dest/"preflight.json").write_text(json.dumps(timeline),encoding="utf8")
                return
    scene.frame_set(0)
    if scene.frame_end!=first-1:
        raise ValueError("The scene and plan must cover the same number of frames")
    if (scene.render.fps!=plan["fps"] or scene.render.fps_base!=1 or scene.render.resolution_percentage!=100
            or (scene.render.resolution_x,scene.render.resolution_y)!=(plan["width"],plan["height"])):
        raise ValueError("Edited stage must keep the planned frame rate and picture size")
    if (dest/"mix.wav").is_file():
        editor = scene.sequence_editor or scene.sequence_editor_create()
        old = editor.strips.get("TakeFive dialogue")
        if old:
            editor.strips.remove(old)
        voice = editor.strips.new_sound("TakeFive dialogue",str(dest/"mix.wav"),1,0)
        voice.sound.pack()
        scene.render.use_sequencer = False
        scene.sync_mode = 'AUDIO_SYNC'
    bpy.context.preferences.filepaths.save_version = 0
    if mode=="build" or (dest/"mix.wav").is_file():
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/"stage.blend"),relative_remap=False)
    if mode=="remix":
        # The verified picture cache supplies the timeline, guides and frames.
        return
    (dest/"timeline.json").write_text(json.dumps(timeline,indent=2),encoding="utf-8")
    # Also direct renders from a user-edited .blend into this run's own folder.
    scene.render.filepath = str(dest/"clay"/"frame-")
    for node in scene.compositing_node_group.nodes:
        if node.type=="OUTPUT_FILE":
            node.directory = str(dest/node["steering_pass"])
    scenesettings = {"engine":scene.render.engine,"cycles_device":scene.cycles.device,
                     "compositor_device":scene.render.compositor_device,"rigs":[o.name for o in scene.objects if o.type=="ARMATURE"],
                     "frames":scene.frame_end-scene.frame_start+1,"fps":scene.render.fps}
    (dest/"blender-settings.json").write_text(json.dumps(scenesettings,indent=2),encoding="utf-8")
    bpy.ops.render.render(animation=True)


if __name__=="__main__":
    main()
