"""Run directly with TakeFive's Python. Check real transforms in a temporary Blender scene."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TRAY = (ROOT/"tests/tray.txt").read_text("utf8")
APARTMENT = (ROOT/"tests/apartment.txt").read_text("utf8")
sys.path[:0] = [str(ROOT), str(ROOT/"steering")]

OFFICE = """Cast Sam (Ryan): A man in a blue suit.
Prop tray: A tray
Size tray: 36 x 26 x 6 cm
Prop cup: A ceramic mug
Prop phone: A telephone base
Asset phone: phone_base
Prop receiver: A telephone handset
Asset receiver: handset
Prop computer: A closed laptop
Place cup: tray.inside center
Place tray: desk.top left
Place receiver: phone.dock
Place phone: desk.top right
Place computer: desk.top center
INT. Office
Camera: insert
The @receiver rests in its cradle.

Camera: insert
Sam opens @computer.

Camera: insert
Sam closes @computer.

Camera: insert
Sam lifts @receiver.

Camera: medium
Sam holds @receiver.
"""


def stages():
    from steering.episode import stage_plan
    from takefive.prop_tracks import stage_objects
    from takefive.screenplay import casting_notes, screenplay

    previous = None
    examples = ROOT/"examples/no-vacancy"
    stories = [(examples/name).read_text("utf8") for name in ("01.txt","02.txt")]
    for i,text in enumerate([*stories,OFFICE,TRAY,APARTMENT]):
        plan = screenplay(casting_notes(text)[0], previous if i==1 else None)
        stage_objects(plan)
        n = len(plan["shots"])
        timing = dict(starts=[i*24 for i in range(n)], lengths=[24]*n, frames=n*24)
        previous = plan["state"]
        yield stage_plan(plan, timing, [])


def check(plan, dest):
    import bpy
    from mathutils import Vector
    import blender_film
    from prop_rig import grip
    from steering.rooms import framing_error

    scene = blender_film.bake(plan, dest)
    roots = {ob["story_prop"]:ob for ob in scene.objects if ob.get("story_prop")}
    furniture = [ob for ob in scene.objects if ob.get("support_id")]
    assert len(furniture)==sum(len(p.get("furniture",{})) for p in plan["sets"].values())
    assert all(ob.get("tf_id") and ob.type=="MESH" and not ob.library for ob in furniture)
    cameras = {m.frame:m.camera for m in scene.timeline_markers if m.camera}
    def first_hit(camera,point):
        start = camera.matrix_world.translation
        hit,_,_,_,obj,_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(),start,(point-start).normalized())
        assert hit, (camera.name,point)
        return obj
    first = grips = hinges = placements = inserts = 0
    for shot in plan["shots"]:
        offset = Vector((25*list(plan["sets"]).index(shot["set"]),0,0))
        if any(a.get("seat") for a in shot["actors"].values()):
            scene.frame_set(first)
            for role,actor in shot["actors"].items():
                seat = actor["seat"]
                rig = bpy.data.objects[role]
                chair = next(o for o in furniture if o["support_id"]==seat["support"])
                point = chair.matrix_world @ Vector(chair["anchor_"+seat["anchor"]])
                hip = rig.matrix_world @ rig.pose.bones["thigh.L"].head
                assert (rig.matrix_world.translation-point).xy.length<.0001
                assert abs(hip.z-.095-point.z)<.002
                head = rig.pose.bones["head"]
                target = rig.matrix_world @ ((head.head+head.tail)*.5)
                seen = first_hit(cameras[first],target)
                assert seen.parent==rig or seen.name.startswith(role+" /"), (role,seen.name)
            a,b = [bpy.data.objects[name] for name in shot["actors"]]
            assert (a.location-b.location).length>1.25
            assert abs(abs(a.rotation_euler.z-b.rotation_euler.z)-3.14159)<.001
            samples = blender_film.measure_composition(scene,cameras[first],shot,first)
            assert all(.04<v["face"][0]<.96 for s in samples for v in s["people"].values())
        if shot["camera"]["view"]=="insert":
            samples = blender_film.measure_composition(scene,cameras[first],shot,first)
            error = framing_error(shot,samples)
            assert not error, (shot["id"],error)
            inserts += 1
        for name,track in shot.get("objects",{}).items():
            root = roots[name]
            angles, bases = [], []
            for t in (0,shot["frames"]//2,shot["frames"]-1):
                scene.frame_set(first+t)
                active = [ob for ob in root.children if abs(ob.location.z)<.001]
                assert len(active)==1, (shot["id"], name, active)
                mesh = active[0]
                assert mesh.get("tf_id") and not mesh.data.library
                lid = next((o for o in mesh.children if "shut_angle" in o),None)
                if track["interaction"]=="change":
                    assert lid is not None, (name,mesh.name)
                    angles.append(lid.rotation_euler.x)
                    bases.append(mesh.matrix_world @ Vector(mesh["anchor_base"]))
                    continue
                if t and t!=shot["frames"]-1 and track["start"]!=track["end"]:
                    continue
                p = track["end"] if t else track["start"]
                assert mesh["tf_id"]==p["asset"]
                if p.get("xyz"):
                    error = (mesh.matrix_world.translation-Vector(p["xyz"])-offset).length
                    assert error<.0001, (shot["id"],name,error)
                    if p["support"]=="dining_table":
                        table = next(o for o in furniture if o["support_id"]=="dining_table")
                        top = max((table.matrix_world @ Vector(c)).z for c in table.bound_box)
                        base = min((mesh.matrix_world @ Vector(c)).z for c in mesh.bound_box)
                        assert abs(base-top)<.002,(name,base-top)
                        if shot["camera"]["view"]=="insert":
                            hit = first_hit(cameras[first],mesh.matrix_world @ Vector((0,0,.03)))
                            assert hit==mesh,(mesh.name,hit.name)
                    placements += 1
                if p.get("support") in roots:
                    origin = roots[p["support"]].matrix_world @ Vector(p["local"])
                    assert (mesh.matrix_world.translation-origin).length<.0001, (shot["id"],name,origin)
                if p["holder"] in shot["actors"]:
                    contact = grip(bpy.data.objects[p["holder"]],p["hand"])
                    side = "anchor_left" if p["hand"]=="L" else "anchor_right"
                    anchor = mesh["anchor_grip"] if "anchor_grip" in mesh else mesh[side]
                    error = (mesh.matrix_world @ Vector(anchor)-contact).length
                    assert error<.0001,(shot["id"],name,error)
                    grips += 1
            if angles:
                assert max(angles)>1.75 and min(angles)<.001 and .4<angles[1]<1.4,angles
                assert max((v-bases[0]).length for v in bases)<.0001
                hinges += 1
        first += shot["frames"]
    print(f"{plan['title']}: {len(furniture)} furnishings, {placements} placements, "
          f"{grips} grips, {hinges} hinges and {inserts} insert cameras checked")
    return grips,hinges


if __name__=="__main__":
    if "--" in sys.argv:
        dest = Path(sys.argv[-1])
        plans = json.loads((dest/"stages.json").read_text("utf8"))
        results = [check(plan,dest) for plan in plans]
        assert sum(r[0] for r in results)>=6 and sum(r[1] for r in results)==3
    else:
        from takefive.script import binary
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp)/"stages.json").write_text(json.dumps(list(stages())),encoding="utf8")
            subprocess.run([binary("blender"),"-b","--factory-startup","--disable-autoexec","-noaudio",
                            "--python-exit-code","1","--python",str(Path(__file__).resolve()),"--",temp],check=True)
