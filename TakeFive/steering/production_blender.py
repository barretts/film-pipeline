"""Blender implementation of a staged performance. Each shot observes the same animated objects."""
import json
from math import cos, pi, sin

import bpy
from mathutils import Quaternion,Vector
from takefive import stage, acting
from blender_stage import build_rig, apply_pose, outputs
import physical_sets


def character(name,appearance):
    rig = build_rig(name,appearance)
    rig["performer"] = name
    controls = {}
    for side in ("L","R"):
        target = stage.empty(name+" • Reach "+side)
        target.empty_display_type = "SPHERE"
        target.empty_display_size = .035
        joint = rig.pose.bones["forearm."+side]
        joint.ik_stretch = .42
        rig.pose.bones["upper_arm."+side].ik_stretch = .42
        ik = joint.constraints.new("IK")
        ik.name = "Reach "+side
        ik.target = target
        ik.chain_count = 2
        ik.use_tail = True
        ik.use_stretch = True
        controls[side] = target,ik
    mouth = next(o for o in rig.children if o.name.startswith(name+" / Mouth"))
    mouth.shape_key_add(name="Rest")
    smile = mouth.shape_key_add(name="Smile")
    for point in smile.data:
        corner = (point.co.y/.024)**2
        point.co.y *= 1.48
        point.co.z += .017*corner-.003
    speech = mouth.shape_key_add(name="Speech")
    for point in speech.data:
        point.co.z = 1.593+(point.co.z-1.601)*3.5
    return rig,controls,speech,smile


def animate_actor(rig_data,name,value,shot,frame,t,phase,levels):
    rig,controls,speech,smile = rig_data
    c = shot["physical"]
    acting_here = c["actor"]==name
    speak = acting_here and c["op"]=="say"
    active = acting_here and c["op"] in ("take","place","aim","touch","press","give","carry","open","close")
    down = 0.
    if active:
        down = acting.ease(phase,0,.26)*(1-acting.ease(phase,.8,1.))
    nod = (max(0.,sin(phase*pi*2-.7))*.4 if speak else 0.)+down*.8
    gesture = dict(nod=nod,lean=down*.22,talk=.19*sin(pi*phase) if speak else 0.)
    choice = c.get("gesture") if acting_here else None
    if choice=="nod":
        gesture["nod"]=sin(pi*phase)**2
    if choice=="glance down":
        gesture["nod"]=1.38*acting.ease(phase,.09,.38)*(1-acting.ease(phase,.65,.96))
    if choice=="still":
        gesture={}
    gesture["look"]=value.get("eyeline",0.)/.70
    if "glance" in value and not choice:
        yaw,pitch,weight=value["glance"]
        gesture["look"]+=(yaw/.70-gesture["look"])*weight
        gesture["nod"]+=(pitch/.25-gesture["nod"])*weight
    apply_pose(rig,(*value["xy"],0),value["yaw"],value["distance"],value["gait"],
               gesture=gesture,seated=c["op"]=="sit" and acting_here)
    if choice=="shake head":
        head=rig.pose.bones["head"]
        head.rotation_quaternion=Quaternion((0,1,0),.25*sin(phase*pi*4)*sin(phase*pi))@head.rotation_quaternion
    for attr in ("location","rotation_euler"):
        rig.keyframe_insert(data_path=attr,frame=frame,group="Performance")
    for pb in rig.pose.bones:
        pb.keyframe_insert(data_path="rotation_quaternion",frame=frame,group=pb.name)
    for side,(target,ik) in controls.items():
        grip = value["hands"].get(side)
        ik.influence = grip["weight"] if grip else 0.
        ik.keyframe_insert(data_path="influence",frame=frame,group="Hand contacts")
        if grip:
            shoulder = Vector(acting.offset(value["xy"],value["yaw"],0,.235 if side=="L" else -.235,1.43))
            point = Vector(grip["point"])
            wrist = point+(shoulder-point).normalized()*.045
            target.location = wrist
            target.keyframe_insert(data_path="location",frame=frame,group="Grip target")
    speech.value = levels[shot["id"]][t] if speak and levels else 0.
    speech.keyframe_insert(data_path="value",frame=frame)
    smile.value = (.71*sin(pi*phase) if choice=="smile" or acting_here and not choice
                   and any(e["op"]=="react" for e in c["also"]) else 0.)
    smile.keyframe_insert(data_path="value",frame=frame)


def camera_pose(shot,world,samples,t):
    """Choose an eye line on one side of the action axis. Lens changes affect the projection only."""
    c = shot["physical"]
    name = c["actor"]
    cam = shot["camera"]
    view = cam["framing"]
    actor = samples[t]["people"][name]
    origin = Vector((*actor["xy"],1.48))
    if view in ("detail","high-angle","overhead"):
        high_angle=view!="detail"
        if c["op"] in ("open","close"):
            # Photograph the interior from the catch side. Neither a top view nor
            # the operator's side can show the cover and the inside simultaneously.
            item=c["item"]
            w,d,h=world["objects"][item]["model"]["size"]
            pose=samples[0]["items"][item]
            angle=pose["yaw"]
            target=Vector(pose["xyz"])+Vector((0.,0.,h*.5+d*.29))
            side=.55 if c["before"]["people"][name]["side"]=="behind" else -.55
            axis=Vector((side*cos(angle)+sin(angle),side*sin(angle)-cos(angle),1.0 if high_angle else .66))
            distance=max(.27,(w+.5*d)*cam["lens"]/11.2+d*.55)
            return target+axis.normalized()*distance,target
        # Frame the whole swept contact volume. Moving an actor to fit the insert would break continuity.
        points = [Vector(samples[i]["items"][n]["xyz"]) for n in shot["props"]
                  for i in (0,round(c["contact"]*(len(samples)-1)),len(samples)-1)]
        if not points:
            raise ValueError(shot["id"]+" has no object to photograph")
        low = Vector(tuple(min(p[k] for p in points) for k in range(3)))
        high = Vector(tuple(max(p[k] for p in points) for k in range(3)))
        target = (low+high)*.5+Vector((0,0,.063))
        extent = (high-low).length
        distance = max(.68,min(1.83,extent*1.48+.44))
        fixture = world["room"]["fixtures"].get(c["at"],{})
        theta = fixture.get("yaw",0.)
        tangent = Vector((cos(theta),sin(theta),0))
        frontage = Vector((sin(theta),-cos(theta),0))
        if fixture.get("form") in (*acting.DISPLAYS,*acting.SURFACES) and c["op"] in ("take","place"):
            from takefive.sightlines import grip_side
            # The wrist can cross to the other end of the counter as the actor
            # pivots out. Pick the side using the grip, not the initial shoulders.
            grip = samples[-1 if c["op"]=="take" else 0]
            side = grip_side(theta,grip["people"][name]["xy"],grip["items"][c["item"]]["xyz"])
            if fixture["form"] in acting.DISPLAYS:
                axis = (tangent*side*.75+frontage*.73+Vector((0,0,.49)) if high_angle
                        else tangent*side+frontage*.39+Vector((0,0,.15)))
            else:
                near=-1 if c["before"]["people"][name]["side"]=="behind" else 1
                axis = (tangent*side+frontage*near*(.39 if high_angle else .23)
                        +Vector((0,0,.92 if high_angle else .53)))
        elif c["op"] in ("aim","touch","press"):
            # Look along the worktop from the end next to the operating hand.
            side = -1 if c["before"]["people"][name]["side"]=="behind" else 1
            axis = side*tangent+frontage*(.51 if high_angle else .28)+Vector((0,0,.99 if high_angle else .61))
            if c["op"] in ("touch","press"):
                from takefive.sightlines import contact_angle
                axis=Vector(contact_angle(world,c,samples[0],target,distance,cam["lens"],axis,side))
        else:
            a = actor["yaw"]
            flank=.57 if high_angle else .38
            axis = Vector((sin(a)*.88-cos(a)*flank,-cos(a)*.88-sin(a)*flank,.94 if high_angle else .38))
        # Fit the whole sweep to a portrait frame, including the tool and its receiver.
        axis.normalize()
        right = Vector((-axis.y,axis.x,0)).normalized()
        up = axis.cross(right)
        for point in points:
            lateral = abs(right.dot(point-target))+.065
            high = abs(up.dot(point-target))+.11
            distance = max(distance,axis.dot(point-target)+cam["lens"]*max(lateral/9.,high/16.))
        return target+axis*distance,target
    if view in ("wide","follow") and c["metres"]>.0:
        if c["op"] in ("enter","exit"):
            f = world["room"]["fixtures"][c["at"]]
            normal = Vector((sin(f["yaw"]),-cos(f["yaw"]),0))
            lateral = Vector((cos(f["yaw"]),sin(f["yaw"]),0))
            axis = (normal-lateral*.31).normalized()
            target = Vector((*actor["xy"],1.04))
            # An approaching subject stays at a readable size in portrait.
            if "track_offset" in cam:
                from takefive.sightlines import track_offset
                return target+Vector(track_offset(cam,t/(len(samples)-1),c["contact"])),target
            return target+axis*3.05+Vector((0,0,.43)),target
        delta = Vector((*c["path"][-1],0))-Vector((*c["path"][0],0))
        side = Vector((delta.y,-delta.x,0)).normalized()
        if side.x>0:
            side = -side
        target = Vector((*actor["xy"],1.14))
        if c["item"] in samples[t]["items"]:
            prop = Vector(samples[t]["items"][c["item"]]["xyz"])
            target.xy = target.xy.lerp(prop.xy,.32)
        if "track_offset" in cam:
            return target+Vector(cam["track_offset"]),target
        return target+side*2.56+delta.normalized()*.59+Vector((0,0,.68)),target
    others = [v for k,v in samples[t]["people"].items() if k!=name]
    forward = Vector((cos(actor["yaw"]),sin(actor["yaw"]),0))
    partner = Vector((*others[0]["xy"],1.48)) if others else origin+forward*1.3
    front = (partner-origin).normalized()
    if (partner-origin).length<.35:
        front = forward
    across = Vector((-front.y,front.x,0.))
    if across.x>.01 or abs(across.x)<.01 and across.y>0:
        across=-across
    if view in ("pair","wide"):
        target = (origin+partner)/2 if others else origin.copy()
        target.z=1.17
        return target+across*3.44+front*.72+Vector((0,0,.36)),target
    target = origin+Vector((0,0,.015 if view=="close" else -.05))
    if view=="shoulder":
        # Project the back shoulder just inside the portrait safe area. Match the
        # angle to the actual lens and actor spacing instead of a fixed offset.
        distance = (partner-origin).length
        rim = .25+.73*10.125/cam["lens"]*.58
        lateral = rim+(.73/max(.45,distance))*(rim-.045)
        pos = partner+front*.73+across*lateral+Vector((0,0,.134))
        return pos,target+across*.045
    d = 1.15 if view=="close" else 1.63
    axis = (front*.76+across*.65).normalized()
    if c["op"]=="say" and view in ("close","medium"):
        # Leave a clear off-axis eyeline and room for a small head turn. At 41
        # degrees the photo model often hid the far cheek and compressed the lips.
        angle = (24 if view=="close" else 30)*pi/180
        axis = front*cos(angle)+across*sin(angle)
    pos = origin+axis*d+Vector((0,0,.101))
    target+=across*.038
    if view=="medium" and c["op"]=="say":
        from takefive.sightlines import hand_pan
        for hand in actor["hands"].values():
            if hand["weight"]<.95 or hand["prop"] not in samples[t]["items"]:
                continue
            point=Vector(samples[t]["items"][hand["prop"]]["xyz"])-pos
            ray=(target-pos).normalized()
            right=ray.cross(Vector((0,0,1))).normalized()
            target+=right*hand_pan(cam["lens"],(target-pos).length,point.dot(ray),point.dot(right))
            break
    return pos,target


def camera_for(shot,world,samples,scene,first,walls,doors):
    cam = shot["camera"]
    pos,target = camera_pose(shot,world,samples,0)
    camera = stage.camera(shot["id"]+" / "+cam["framing"],pos,target,cam["lens"])
    camera["interval"] = shot["beat_id"]
    marker = scene.timeline_markers.new(shot["id"]+" / "+shot["set"],frame=first)
    marker.camera = camera
    moving = cam["move"]!="still"
    bounds = world["room"]
    positions = []
    if moving:
        for i in range(len(samples)):
            p,q = camera_pose(shot,world,samples,i) if cam["move"]=="track" else (pos.copy(),target.copy())
            phase = acting.ease(i/(len(samples)-1))
            if cam["move"]=="push":
                p = p.lerp(q,.13*phase)
            elif cam["move"] in ("left","right"):
                right=(q-p).cross(Vector((0,0,1))).normalized()
                p += right*(.19*phase*(1 if cam["move"]=="right" else -1))
            positions.append(p)
            camera.location=p
            camera.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler()
            for attr in ("location","rotation_euler"):
                camera.keyframe_insert(data_path=attr,frame=first+i,group="Camera path")
    else:
        positions = [pos]
    # A wall outside the view frustum may be between a wide camera and the set.
    for wall,root in walls.items():
        k = 0 if wall in ("left","right") else 1
        wall_dist = (bounds["width"] if k==0 else bounds["depth"])/2
        sign = 1 if wall in ("right","back") else -1
        omit = any(sign*point[k]>=wall_dist-.14 for point in positions)
        parts=list(root.children)
        for key,hinge in doors.items():
            if bounds["fixtures"][key].get("wall")==wall:
                # The camera can travel behind a removable set wall. Its jamb,
                # trim and handle must leave the sight line along with that wall.
                parts.extend(hinge.parent.children_recursive)
        for child in parts:
            child.hide_render=omit
            child.keyframe_insert(data_path="hide_render",frame=first)
    return camera


def costume_changes(plan,rigs):
    for name,(rig,*_) in rigs.items():
        skin=plan["cast"][name]["skin"]
        colors=[s["costumes"][name] for s in plan["shots"]]
        cuts=[s.get("sleeves",{}).get(name,"short") for s in plan["shots"]]
        # The basic rig has covered upper arms and bare forearms. Paint the two
        # segments separately so even a same-color change of sleeve length reads.
        tracks=[
            (("Parka","Collar"),colors,colors[0]),
            (("upper_arm",),[skin if c=="sleeveless" else v for c,v in zip(cuts,colors)],colors[0]),
            (("forearm",),[v if c=="long" else skin for c,v in zip(cuts,colors)],skin)]
        for prefixes,values,initial in tracks:
            if all(v==initial for v in values):
                continue
            garment=bpy.data.materials.new(name+" / Wardrobe / "+prefixes[0])
            garment["changing_costume"]=True
            stage.MATERIALS[garment.name]=garment
            pieces=[part for part in rig.children if part.name.split(" / ")[-1].startswith(prefixes)
                    and part.material_slots]
            for part in pieces:
                part.material_slots[0].material=garment
            for shot,color in zip(plan["shots"],values,strict=True):
                garment.diffuse_color=stage.color(color)
                for frame in (shot["start"],shot["start"]+shot["frames"]-1):
                    garment.keyframe_insert(data_path="diffuse_color",frame=frame)
                    for part in pieces:
                        part.color=stage.color(color)
                        part.keyframe_insert(data_path="color",frame=frame)


def bake(plan,dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage.MESHES.clear()
    stage.MATERIALS.clear()
    scene = bpy.context.scene
    scene.render.resolution_x,scene.render.resolution_y = plan["width"],plan["height"]
    scene.render.resolution_percentage,scene.render.fps = 100,plan["fps"]
    world = plan["world"]
    doors,props,signals,walls,lids = physical_sets.build(world)
    rays = {}
    for shot in plan["shots"]:
        c = shot["physical"]
        tool = world["objects"].get(c["item"])
        if c["op"]=="aim" and tool and tool["form"]=="hand_tool" and tool["response"]=="scanner":
            rays[shot["id"]] = stage.cyl(shot["id"]+" • Read light",(0,0,0),.004,.2,"FF2114")
    rigs = {k:character(k,v) for k,v in plan["cast"].items()}
    costume_changes(plan,rigs)
    for index,(rig,*_) in enumerate(rigs.values(),1):
        for child in rig.children:
            child.pass_index = index
    levels = json.loads((dest/"levels.json").read_text()) if (dest/"levels.json").is_file() else {}
    outputs(scene,dest,.3,7.,len(rigs))
    first = 0
    for index,shot in enumerate(plan["shots"]):
        c,n = shot["physical"],shot["frames"]
        samples = [acting.sample(world,c,i/(n-1)) for i in range(n)]
        camera = camera_for(shot,world,samples,scene,first,walls,doors)
        if first==0:
            scene.camera = camera
        contact = first+round(c["contact"]*(n-1))
        scene.timeline_markers.new("Action / "+shot["beat_id"]+" / "+c["op"],frame=contact)
        for t,state in enumerate(samples):
            frame = first+t
            for name,rig in rigs.items():
                state["people"][name]["eyeline"]=acting.eyeline(state["people"],name,plan["shots"],index,t/(n-1))
                animate_actor(rig,name,state["people"][name],shot,frame,t,t/(n-1),levels)
            for name,obj in props.items():
                pose = state["items"][name]
                obj.location = pose["xyz"]
                obj.rotation_euler.z = pose["yaw"]
                for attr in ("location","rotation_euler"):
                    obj.keyframe_insert(data_path=attr,frame=frame,group="Possession and contact")
                if name in lids:
                    lids[name].rotation_euler.x=pose["lid"]
                    lids[name].keyframe_insert(data_path="rotation_euler",index=0,frame=frame,group="Hinge")
                if name in signals:
                    signals[name].hide_render = not pose["signal"]
                    signals[name].keyframe_insert(data_path="hide_render",frame=frame)
            for name,door in doors.items():
                door.rotation_euler.z = state["doors"].get(name,0.)
                door.keyframe_insert(data_path="rotation_euler",frame=frame)
            for key,beam in rays.items():
                enabled = key==shot["id"] and state["items"][c["item"]]["signal"]
                beam.hide_render = not enabled
                beam.keyframe_insert(data_path="hide_render",frame=frame)
                if enabled:
                    tool,target = (state["items"][c[k]] for k in ("item","target"))
                    a = world["objects"][c["item"]]["model"]["anchors"]["target"]
                    point = acting.offset(tool["xyz"],tool["yaw"],*a)
                    point[2] += tool["xyz"][2]
                    end = target["xyz"].copy()
                    end[2] += world["objects"][c["target"]]["model"]["size"][2]*.6
                    stage.between(beam,point,end,.005)
                    for attr in ("location","rotation_quaternion","scale"):
                        beam.keyframe_insert(data_path=attr,frame=frame)
        first += n
    scene.frame_start,scene.frame_end = 0,first-1
    scene.frame_set(0)
    return scene
