"""Compile cast, locations and story beats into local FLUX and H3 conditioning."""
import re
import subprocess
import json

from takefive.script import binary, digest
from takefive.casting import camera_view
from takefive import prop_photos
from takefive.screenplay import active_cast, tag
from steering.rooms import SURFACES, scene_order


CAMERAS = {"close":"angled close-up with a slight tilt","medium":"medium shot angled slightly down from one side",
           "wide":"wide establishing shot tilted slightly down from one side",
           "insert":"oblique detail insert from slightly above"}
STYLE = "Naturalistic live-action cinema, plausible materials, practical light, realistic proportions."
SERIAL_STYLE = ("A cinematic live-action drama shot on 35mm film. Warm highlights and rich teal shadows, "
                "true skin texture, expressive eyes, shallow focus, soft practical lighting, subtle grain.")


def seed_for(seed, stage, name):
    return int(digest(seed,stage,name)[:8],16)


def tripod_direction(shot):
    """Give a locked shot physical constraints like the earlier fixed-camera takes."""
    lens = shot.get("lens","").strip().casefold()
    # A Camera note takes precedence. In action prose require a camera direction,
    # so "Eli stands still" doesn't freeze an otherwise moving composition.
    direction = lens or shot.get("action","").casefold()
    camera_lock = re.search(
        r"\b(?:no camera movement|camera (?:is|stays|remains) (?:still|fixed|stationary|locked|static))\b",
        direction)
    people = shot["visible"]
    insert = shot.get("camera")=="insert" and not people and not shot.get("classic")
    hold = insert and re.search(r"(?:^|,\s*)(?:fixed(?: on| overhead)?\b(?! focus)|still(?:,|$))",lens)
    if not camera_lock and not hold and not re.search(r"\b(locked|static|still camera|camera still|fixed camera|and still|tripod)\b",lens):
        return ""
    if insert:
        return ("Locked tripod camera. Static shot, camera locked off, no camera movement. "
                "Keep the same lens, field of view, scale and background throughout. "
                "Only the specified action moves within the frame.")
    if len(people)!=1 and "tripod" not in lens:
        return ""
    movement = ("Keep the head and torso at the original distance from the lens. Allow blinking, natural "
                "lip movement, subtle expressions and the specified gestures." if len(people)==1 else
                "Only the specified action moves within the frame.")
    return ("Locked tripod camera. Preserve exactly the original framing, camera position, lens, subject "
            f"size and background geometry for the entire shot. {movement} Keep the camera and background stationary.")


def dialogue_direction(shot, labels, setting, style, lines, start, end, guided):
    lens = shot.get("lens") or ""
    movement = re.search(
        r"\b(?:dolly|pan|tilt|zoom|truck|crane|arc|tracking|handheld|push[ -]in|pull[ -]out|"
        r"moving shot|movement to|camera (?:moves|pans|follows|tracks|pushes|pulls|tilts|zooms))\b",
        lens or " ".join(re.findall(r"camera\s+\w+",shot["action"],re.I)),re.I)
    locked = not guided and (bool(tripod_direction(shot)) or not movement)
    camera = f"One continuous {CAMERAS[shot['camera']]}."
    if lens:
        camera += " "+lens.rstrip(".")+"."
    if locked:
        camera += " Static shot, camera locked off, no camera movement."
    action = shot.get("stage_direction",shot["action"]) if guided else shot["action"]
    if shot.get("performance"):
        from takefive.scene_director import PERFORM
        perf = shot["performance"]
        action += " "+{"after":"After the first phrase","before":"Before speaking","speech":"As speech begins"}[perf["cue"]]+", "+PERFORM[perf["response"]]
    if shot.get("coverage")=="shoulder":
        camera += " Over the shoulder. The foreground listener stays turned away, only S1 speaks."
    if guided:
        camera += (" Reproduce the movement, framing, and camera path of <Video 1>. "
                   "Replace the animated stand-in with the live actor from <Picture 1>.")
    subject = " ".join(labels).replace("..",".").rstrip(".")
    performance = []
    for line in lines:
        onset = (line["at_sample"]-start)/48000
        stop = (min(end,line["at_sample"]+line["samples"])-start)/48000
        tone = f" ({line['tone']})" if line["tone"] else ""
        text = line["text"]
        if line.get("cut_before"):
            text = text[:-len(line["cut_before"])].rstrip()
        performance.append(f'[{onset:.2f}-{stop:.2f}] S1 speaks clearly{tone} <d>[English] {text} </d>')
    prefix = (f"For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced. "
            "The composition retains the character and scene from the opening frame.\n\n"
            f"S1 is the person in <Picture 1>, {subject}. {setting}\n\n{style} {camera}\n\n"
            f"integrated_multimodal_description:\n[Shot 1] [0.00-{(end-start)/48000:.2f}] ")
    sound = ("\n\noverall_soundscape:\nS1's clear voice follows the supplied recording. Faint room tone, no other speech."
             "\nnon_diegetic_music: None.\n")
    spoken = "\n".join(performance)
    prompt = prefix+action+" S1's lips form each word and relax in the pauses.\n"+spoken+sound

    # A turn or reaction can dominate a short line even across multiple seeds.
    # The second take prioritizes speech without changing its timing or words.
    focus = ("S1 is talking. The face is clearly visible in three-quarter view throughout the line. "
             "The jaw and lips move distinctly in sync with the voice, then the mouth closes.")
    if guided:
        focus += " Follow the movement in <Video 1> while speaking."
    tail = ""
    if not guided and (end-start)/48000-stop>1.:
        turn = re.search(r"\bturns? (?:towards?|to|away from) [^.,;]+",action,re.I)
        if turn:
            gesture = re.split(r"\s+and\s+|\s+then\s+",turn[0],flags=re.I)[0]
            tail = f"\n[{stop+.25:.2f}-{(end-start)/48000:.2f}] After speaking, S1 {gesture} in silence."
    return prompt, locked, prefix+focus+"\n"+spoken+tail+sound


def filmed_surface(room, tracks):
    # The guest ledge on the reception model is ivory above a fluted walnut front.
    if room.get("furniture") and any(p.get("support")=="reception" and p.get("surface")=="ledge"
            for obj in tracks.values() for p in (obj["start"],obj["end"])):
        return "polished pale ivory stone"
    return SURFACES[room.get("kit","neutral")]


def rear_approach(shot):
    if (shot["camera"]["view"]=="wide" and shot["camera"]["move"]=="still" and
            len(shot["actors"])==2 and not shot["props"] and not any(
                o["start"]["holder"] for o in shot.get("objects",{}).values())):
        return next((r for r,a in shot["actors"].items() if a["from"]=="far" and a["to"]=="work"),None)


def tabletop(shot,stage,tracked,phase,diagram,room):
    """Photograph only the named subjects. Bind positions and the acting hand to the diagram."""
    references = [diagram]
    texture = filmed_surface(room,tracked)
    view = "High-angle detail shot looking diagonally down from one side."
    prompt = [f"{view} Turn the diagram in image 1 into a realistic live-action photograph. "
              f"Maintain that exact composition, camera and scale. Warm {texture} fills every edge."]
    held = False
    for n in shot["props"]:
        obj = tracked[n]
        pose = obj[phase]
        prop = stage["props"][n]
        references.append(prop_photos.photo(n,prop,pose))
        side = pose.get("side") or obj["end" if phase=="start" else "start"].get("side","center")
        who = f"The object in image {len(references)}"
        if pose["holder"]:
            held = True
            edge = shot.get("hand_edge","right")
            skin = shot["cuffs"].get(pose["holder"],{}).get("skin")
            color = "deep brown" if skin=="855444" else "light"
            prompt.append(f"{who} is held in one {color} hand entering from the {edge} edge, "
                          f"just above the {side} of the surface.")
        else:
            prompt.append(f"{who} is resting on the {side} of the surface by itself, untouched.")
        prompt.append(prop_photos.description(prop,pose)+".")
    prompt.append("Show only this one hand." if held else "The hand has left the shot. No people or fingers.")
    prompt.append("Keep every object separate and show each one exactly once, with its original shape, details and colours. No faces or text.")
    return dict(references=references,prompt=" ".join(prompt))


def tabletop_movement(shot,stage,tracked):
    """One interaction, with the other objects already present in the opening photo."""
    moving = [(n,o) for n,o in tracked.items() if o["start"]!=o["end"]]
    if len(moving)!=1 or any(o["start"]["holder"] for n,o in tracked.items() if n!=moving[0][0]):
        return None
    name,obj = moving[0]
    if obj["interaction"] not in ("place","lift"):
        return None
    edge = shot.get("hand_edge","right")
    view = "tight high-angle three-quarter"
    action = prop_photos.description(stage["props"][name],obj["start"])
    parts = [f"Continuous {view} live action shot, camera fixed. Keep the exact layout of <Picture 1>.",
             f"Exactly one hand at the {edge} edge. It handles only the {action}"]
    if obj["interaction"]=="place":
        parts.append(f"The fingertips gently lower it onto the surface, release it there, "
                     f"then withdraw completely through the {edge} edge.")
    else:
        parts.append(f"The fingers enter from the {edge} edge, pinch it and slowly lift it just above the surface.")
    for n,other in tracked.items():
        if n==name:
            continue
        pose = other["start"]
        label = prop_photos.description(stage["props"][n],pose)
        parts.append(f"Stationary background detail at the {pose['side']}: {label} It stays untouched and still.")
    parts.append("Only that single hand moves. Keep the rest of the frame empty of people. No cuts or zoom.")
    return " ".join(parts)


def grounded_frames(shot,stage,recipe,diagram,projections):
    """Preserve room orientation without turning tiny set dressing into giant foreground props."""
    room = stage["sets"][shot["set"]]
    cam = shot["camera"]
    if not room.get("furniture") or cam["view"]=="insert":
        return
    recipe["prompt"] = re.sub(r"\b(?:(?:locked|fixed) )?tripod\b","stationary framing",recipe["prompt"],flags=re.I)
    samples = (projections or {}).get(shot["id"],{}).get("projection",[])
    if not samples:
        return
    people = samples[0]["people"]
    roles = list(shot["actors"])
    if cam["view"]=="wide":
        # Close product plates in a distant shot caused floating, life-size objects.
        if room["kit"]=="reception" and len(roles)==2 and not shot["props"] and not any(
                o["start"]["holder"] for o in shot.get("objects",{}).values()):
            guest = rear_approach(shot)
            if guest:
                index = roles.index(guest)+2
                recipe["prompt"] = (f"REAR VIEW of the guest in image {index}, seen from behind. "
                    "The back of the head and jacket face the viewer. The guest walks away from us toward the clerk. "
                    "Only the clerk behind the desk faces the camera. "+recipe["prompt"])
            recipe["prompt"] += (" Clear polished floor. Both people's hands are empty. "
                                 "A walnut counter with a narrow ivory top. All small items rest on the counter.")
        return
    if recipe.pop("custom_wall",False) or room["kit"]!="reception" or cam["focus"] not in people or cam.get("coverage")=="pair":
        return
    role = cam["focus"]
    body = people[role]
    # The desk is the same axis as in steering.furniture. Determine which side
    # the camera sees from actual rig positions, independent of character names.
    behind = body["mark"][1] > room["furniture"]["reception"]["xyz"][1]
    wall = ("Immediately behind the clerk is the teal wall with its neat brass hooks. "
            "The clerk is standing BEHIND the walnut reception counter, its ledge in the foreground."
            if behind else "Behind the guest the lobby recedes into blue glass entry doors with warm brass handles. "
                           "The guest faces the reception counter at the bottom of the frame.")
    refs = recipe["references"]
    if behind and cam["view"]=="close":
        wall = ("Close face portrait filling the frame. Immediately behind the subject is the teal wall "
                "with neat brass hooks softly out of focus. The frame cuts off at the shoulders.")
    elif behind and cam.get("coverage")=="angled":
        wall += " The fluted walnut counter has a narrow polished pale ivory stone top."
    if not refs or refs[-1]!=diagram or len(refs)<3:
        return
    # The shoulder itself is already in the diagram. A second portrait can produce a third person.
    shoulder = cam.get("coverage")=="shoulder"
    person = stage["cast"][role]
    pose = "One person alone."
    if shoulder:
        partner = people[cam["partner"]]
        edge = "left" if partner["face"][0] < body["face"][0] else "right"
        pose = f"A single blurred shoulder from behind at the extreme {edge} edge. Only one face is visible."
    recipe["references"] = [diagram,*refs[1:-2 if shoulder else -1]]
    gaze = "left" if body["look"][0] < body["face"][0] else "right"
    messages = [f"Transform the staging diagram in image 1 into a natural cinematic photograph. {wall}",
                "Keep the exact camera position, framing, scale and layout in image 1. "
                "Replace the figure with the real person in image 2, retaining their face and clothing exactly.",
                f"{person['description']} {pose} Eyes directed slightly toward screen {gaze}. "
                "Both eyes and mouth are in focus, lips relaxed, gently angled face. Slight camera tilt."]
    for index,name in enumerate(shot["props"],3):
        track = shot.get("objects",{}).get(name)
        if track:
            obj = track["start"]
            label = prop_photos.description(stage["props"][name],obj)
            action = "held between the fingers near the chest" if obj["holder"]==role else "resting on the desk"
            messages.append(f"Image {index} is the exact small object {action}. {label}")
    if shot["props"]:
        messages.append(shot["script"])
    messages.append("Photorealistic film still. Soft warm hotel lighting, realistic skin and hair. No text.")
    recipe["prompt"] = " ".join(messages)


def camera_layout(shot,frames,labels):
    """Use the first camera projection, never cast order, for a directed photograph."""
    opening = frames[0]
    people = opening["people"]
    features = {"Window":"blue kitchen window","Cupboard":"green cupboards",
                "Reverse shelving":"oak shelves of cream bowls","Teal key wall":"teal wall of brass key hooks",
                "Glass entry":"blue glass entrance doors","Night window":"bedroom window",
                "Daylight window":"daylight window","Reverse paneling":"walnut paneling"}
    anchors = []
    for key,(left,right,_,top) in opening.get("walls",{}).items():
        if shot.get("interval") and top<.36:
            continue
        if shot.get("interval") and key not in features and right-left>.055:
            features[key] = key
        if key in features and right-left>.02:
            where = "at the left edge" if right<.45 else "at the right edge" if left>.55 else "across the background"
            anchors.append(f"{features[key]} {where}")
    wall = ", ".join(anchors) or shot.get("view") or ("the "+shot["place"]+" shown in the diagram")
    prompt = ["Recreate image 1 as a live-action film photograph. Match its exact camera, framing, "
              "figure sizes, positions and background geometry. Replace each stand-in with the specified person.",
              "Background: "+wall.rstrip(".") + "."]
    for i,role in enumerate(shot["visible"]):
        body = people[role]
        x = body["face"][0]
        side = "left" if x<.47 else "right" if x>.53 else "center"
        dx = body["look"][0]-x
        if shot.get("interval") and 105<abs(body["yaw_deg"])<160 and abs(dx)>.03:
            facing = "Rear three-quarter profile, head and body turned toward screen "+("left." if dx<0 else "right.")
        elif abs(body["yaw_deg"])>125:
            facing = "Rear view, back of the head facing us."
        elif shot["cue"]=="typing":
            facing = "Eyes lowered to the work surface."
        elif abs(dx)<.008:
            facing = "Match the figure's head angle."
        else:
            facing = "Looking toward screen "+("left" if dx<0 else "right")+", away from the lens."
        prompt.append(f"Image {i+2} is the person at {side}, {labels[i]} {facing}")
    for i in range(len(shot["visible"]),len(labels)):
        prompt.append(f"Image {i+2} supplies the small object in its staged position. {labels[i]}")
    if shot.get("coverage")=="shoulder":
        near = people[shot["partner"]]["face"][0]
        edge = "left" if near<people[shot["visible"][0]]["face"][0] else "right"
        prompt.append(f"One visible face. Keep the listener's blurred shoulder in the {edge} foreground, "
                      f"back to us, wearing {shot['foreground']}. The subject looks toward that listener.")
    elif len(shot["visible"])==2 and shot.get("coverage")=="pair":
        left,right = sorted(people.values(),key=lambda b:b["face"][0])
        if left["look"][0]>left["face"][0] and right["look"][0]<right["face"][0]:
            prompt.append("Two people facing one another.")
        if anchors and all("at the " in anchor for anchor in anchors):
            prompt.append("Keep the center wall plain between them.")
        prompt.append("Match the arm positions in image 1. Each visible hand connects to one arm.")
    prompt.append(shot["opening"])
    return " ".join(prompt),wall


def returns_to_opening(shot,frames):
    """Only reuse a portrait at the far end of a genuine return to the starting pose."""
    if not shot.get("actors") or shot.get("props") or any(
            obj["start"]!=obj["end"] for obj in shot.get("objects",{}).values()):
        return False
    for role,actor in shot["actors"].items():
        if (actor["action"] not in {"listen","talk","listen_seated","talk_seated"}
                or actor["from"]!=actor["to"] or actor.get("stand") or actor.get("typing")
                or "smile" in actor or any(p["pose"] not in {"talk","nod","look"} for p in actor["poses"])):
            return False
        first,last = (f["people"][role] for f in (frames[0],frames[-1]))
        if (first["mark"]!=last["mark"] or abs(first["yaw_deg"]-last["yaw_deg"])>3
                or any(abs(a-b)>.015 for a,b in zip(first["face"],last["face"],strict=True))):
            return False
    return True


def pickup_pause(shot):
    """Let a stationary actor wait until the planned reach before taking a prop."""
    from takefive.acting import reach_start
    clip=shot.get("physical",{})
    if (clip.get("op")!="take" or clip.get("regrip") or clip.get("metres")!=0 or
            clip.get("gesture") or clip.get("also") or shot.get("dialogue") or clip.get("spoken")
            or clip.get("contact",0)<=.5):
        return 0
    item=clip["item"]
    if (clip["before"]["holders"][item]!=clip["at"] or
            clip["after"]["holders"][item]!=clip["actor"]):
        return 0
    return round(reach_start(clip["contact"])*(shot["frames"]-1))


def follow_camera(shot,frames,take,*,allow_anchor=True):
    """Lock the camera separately from the performance, including the speech retry."""
    cam = shot["camera"]
    moving = cam["move"]!="still" or any(f.get("camera")!=frames[0].get("camera") for f in frames[1:])
    note = ("Match the exact camera travel, perspective changes and pace of <Video 1>. " if moving else
            "Locked tripod camera. No camera movement, zoom or reframing. Keep the framing and lens fixed. ")
    note += "Match <Video 1> for body movement and timing. Keep the furniture and walls fixed in the room."
    if cam.get("coverage")=="shoulder":
        note += (" Keep the foreground shoulder at the same edge throughout. "
                 "The speaker addresses the listener just past that shoulder, never the lens.")
    take["locked_camera"] = not moving
    if (allow_anchor and not moving and "end_frame" not in take and returns_to_opening(shot,frames)):
        # Anchor after the final syllable, including the dry voice handles, before H3 grid padding.
        # No intermediate photo while an actor is speaking or gesturing.
        last = take.get("head",0)+shot["frames"]+take.get("tail",0)-1
        take["photo_frames"] = [0,last]
    elif (allow_anchor and not moving and "end_frame" in take and take.get("photo_frames")==[0]
          and not take.get("head") and not take.get("hold_opening")):
        # One rest pose before the reach. Repeating it after the hand starts
        # moving can pull the actor back to the shelf.
        pause=pickup_pause(shot)
        if 8<=pause<take["end_frame"]-8:
            take["photo_frames"]=[0,pause]
    for field in ("prompt","speech_retry"):
        if field in take:
            take[field] = note+"\n"+take[field]


def match_blocking(project,stage,stills,notes=None,motion=None,equivalents=None,projections=None):
    """Register openings and requested endpoints to the same physical stage."""
    shots = stills["shots"]
    layouts = {}
    previous = None
    manifest = json.loads((project/"blocking"/"guides.json").read_text())["shots"]
    for shot in stage["shots"]:
        place = shot["set"]
        room = stage["sets"][place]
        name,cam = shot["id"],shot["camera"]
        tracked = {n:obj for n,obj in shot.get("objects",{}).items() if n in shot["props"]}
        multiple = (cam["view"]=="insert" and not shot["actors"] and len(tracked)>1 and
                    len(tracked)==len(shot["props"]) and len(shot.get("hands",[]))==1 and
                    any(o["interaction"] in ("place","lift") for o in tracked.values()))
        if not notes and cam["view"]=="insert" and not shot.get("slide") and not tracked:
            continue
        if (notes and cam["view"]=="insert" and not shots[name]["references"] and not shot["actors"] and
                not shot["props"] and notes[name].get("override","").strip().lower() in ("","free","same")):
            # The set has no proxy for an incidental detail like a wall clock.
            # A view of an empty table would replace the requested subject.
            previous = None
            continue
        key = name if notes or shot.get("objects") else (place,cam["view"],cam["focus"],cam.get("side"),tuple(shot["actors"]))
        if key not in layouts:
            ref = "blocking_"+name
            source = (equivalents or {}).get(name,project/"blocking"/manifest[name]["picture"])
            subprocess.run([binary("ffmpeg"),"-nostdin","-v","error","-y","-i",str(source),
                            "-frames:v","1",str(project/"looks"/(ref+".png"))],check=True)
            layouts[key] = ref
        recipe = shots[name]
        projected = recipe.pop("projected_layout",False)
        if projected:
            recipe["references"][0] = layouts[key]
        else:
            recipe["references"].append(layouts[key])
            index = len(recipe["references"])
            recipe["prompt"] = (f"Live action photograph. Image {index} is a staging diagram only. "
                "Use its camera angle, subject positions, scale and background layout. "
                "Replace every proxy with a real human and realistic materials. "+recipe["prompt"])
        if not projected and cam["view"]=="wide" and len(shot["actors"])>1 and room.get("kit")=="reception":
            # The establishing plate has its own perspective. Replace it with
            # the actual shared set layout, keeping the cast image indices.
            recipe["references"] = [layouts[key],*recipe["references"][1:-1]]
            recipe["prompt"] = recipe["prompt"].split("Film still. ",1)[-1].replace(
                "Image 1 supplies only the location and light.",
                "Transform image 1 into a live action film photograph. Preserve the exact count and positions "
                "of the people, the empty floor between them and the long horizontal counter across the back wall.")
        if shot.get("slide") and not projected:
            recipe["prompt"] = (f"Recreate image {index} as a realistic photograph from its exact viewpoint with the "
                f"object from image 1. Entire frame is flat {filmed_surface(room,tracked)}. "
                +shot["script"]+" Macro cinematography, soft amber lighting, realistic anatomy.")
        if tracked and shot.get("hands"):
            fingers = []
            for i,person in enumerate(shot["hands"]):
                clothes = shot["cuffs"][person]
                skin = "deep brown" if clothes["skin"]=="855444" else "light"
                if shot.get("slide"):
                    edge = "far" if i==0 else "near"
                elif any(o["interaction"]=="handoff" for o in tracked.values()):
                    edge = "left" if i==0 else "right"
                else:
                    edge = shot.get("hand_edge","right")
                fingers.append(f"A {skin} hand enters from the {edge} edge.")
            recipe["prompt"] += " "+" ".join(fingers)+" Show only hands and the object. No faces."
        if multiple:
            recipe.update(tabletop(shot,stage,tracked,"start",layouts[key],room))
            if (motion and not shot["dialogue"] and cam.get("move")=="still"
                    and (prompt := tabletop_movement(shot,stage,tracked))):
                # H3 can stage an extra hand for each isolated product photo.
                # Keep the product references in FLUX, then condition H3 on
                # their shared photograph, the guide and the directed ending.
                motion["shots"][name].update(cast=[],locked_camera=True,prompt=prompt)
        if not projected:
            grounded_frames(shot,stage,recipe,layouts[key],projections)
        if motion and not shot["dialogue"] and rear_approach(shot):
            # Asking H3 to show a frontal portrait as well as the back of this
            # actor can summon a second guest halfway through the approach.
            # Use the already cast photograph as the sole picture and keep the guide.
            motion["shots"][name].update(cast=[],locked_camera=True,prompt=(
                "Single locked wide shot. Exactly the two people in <Picture 1> throughout. "
                "Rear view of the guest walking away from the camera until reaching the counter. "
                "The guest's back remains toward us. Only the clerk behind the desk faces us. "
                +shot["script"]+" Keep the desk, walls and camera completely still. "
                "Empty foreground behind the guest. Continuous live action, no cut or zoom."))
        if notes:
            if (previous and previous["set"]==place and previous["camera"]==cam and
                    previous.get("objects")==shot.get("objects") and
                    len(shot["actors"])==1 and shot["actors"].keys()==previous["actors"].keys()
                    and cam.get("move")=="still" and not shot["props"] and not previous["props"]):
                # Begin a continuous performance in the same pose as the preceding cut.
                earlier = "end_"+previous["id"]
                recipe["references"] = [earlier,layouts[key]]
                recipe["prompt"] = ("Hold image 1 exactly, including the expression and gaze. "
                    "Use image 2 for framing only. Photorealistic continuation of the same shot.")
                shots[name] = shots.pop(name)
            # Free motion keeps the opening and Blender steering without a
            # second photograph that can induce an unintended mid-shot cut.
            if notes[name].get("override","").strip().lower() in ("free","same"):
                previous = None
                continue
            previous = shot
            last = shot["frames"]-1
            ref = "blocking_end_"+name
            source = (equivalents or {}).get(name,project/"blocking"/manifest[name]["picture"])
            subprocess.run([binary("ffmpeg"),"-nostdin","-v","error","-y","-i",str(source),
                            "-vf",f"select=eq(n\\,{last})","-frames:v","1",
                            str(project/"looks"/(ref+".png"))],check=True)
            end = "end_"+name
            override = notes[name].get("override")
            ending = override or notes[name]["ending"]
            shots[end] = {"references":[name,ref],"seed":seed_for(recipe["seed"],"end",shot.get("seed_id",name)),
                          "prompt":("Edit the live action photograph in image 1. Keep its people, faces, skin tones, "
                            "clothes, furniture, windows, lighting and architecture exactly the same. "
                            "Image 2 is a diagram of the final framing and pose. Match its positions and scale. "
                            "Maintain photographic realism. "+ending)}
            # Legacy scripts that already address FLUX inputs are complete prompts.
            # A plain-language ending changes only the requested action.
            if override and re.search(r"\bimage\s+[12]\b",override,re.I):
                shots[end]["prompt"] = override
            if shot.get("slide") and not projected:
                # The object must leave the first photo's grip. Prioritize the
                # new spatial layout and keep a clean identity view of the prop.
                shots[end]["references"] = [ref,*recipe["references"][:-1]]
                shots[end]["prompt"] = ("Recreate image 1 as a real film still. Match its object and hand "
                    "positions precisely. Image 2 supplies the object design. "+ending)
            if tracked and cam["view"]=="insert" and not override:
                targets = [prop_photos.photo(n,stage["props"][n],obj["end"]) for n,obj in tracked.items()]
                subjects = " ".join(f"Image {i} supplies the exact {prop_photos.description(stage['props'][n],obj['end'])}."
                                    for i,(n,obj) in enumerate(tracked.items(),2))
                # Give the final pose and product priority. A separate opening
                # reference supplies background colour without overriding the pose.
                view = "Oblique detail insert from above and to one side."
                texture = filmed_surface(room,tracked)
                grip = next((o["end"]["holder"] for o in tracked.values() if o["end"]["holder"]),None)
                hand = ""
                if grip in shot.get("cuffs",{}):
                    skin = "deep brown" if shot["cuffs"][grip]["skin"]=="855444" else "light"
                    hand = f"A single {skin} hand lifts the object clear of the surface, pinched between thumb and forefinger."
                elif shot.get("slide"):
                    hand = "Object at the lower third of the image. Only fingertips at the very edges of the frame."
                shots[end].update(references=[ref,*targets],
                    prompt=(f"Recreate image 1 as a live action macro photograph. {view} Match its positions and scale. "
                            f"Warm amber lighting on a {texture} tabletop. No faces, writing or extra objects. "
                            +subjects+" "+hand+" "+ending))
                if multiple:
                    shots[end].update(tabletop(shot,stage,tracked,"end",ref,room))
                if any(o["interaction"] in ("lift","place","handoff","change") for o in tracked.values()):
                    shots[end]["references"].append(name)
                    i = len(shots[end]["references"])
                    shots[end]["prompt"] += (f" Image {i} supplies ONLY the setting. Keep its exact camera, "
                        "soft background, colours, lighting and surface texture. The new action in image 1 "
                        f"replaces the pose in image {i}.")
            else:
                # A written ending or a wider shot edits the opening in place.
                # Its opening cannot supply an object state we haven't seen yet.
                for n,obj in tracked.items():
                    if obj["start"]["asset"]==obj["end"]["asset"]:
                        continue
                    prop = stage["props"][n]
                    shots[end]["references"].append(prop_photos.photo(n,prop,obj["end"]))
                    if not (override and re.search(r"\bimage\s+[12]\b",override,re.I)):
                        i = len(shots[end]["references"])
                        label = prop_photos.description(prop,obj["end"])
                        shots[end]["prompt"] += f" Image {i} supplies the final look of the {label}"
            motion["shots"][name]["end_frame"] = last


def episode_recipes(plan, timing, events, seed, style, preview=False, retakes=None, *,
                    dialogue_model=None, guided=(), projections=None, photo_retries=(), authored=False):
    """Bind names to the actual images used by both FLUX and H3."""
    state = plan["state"]
    people = state["people"]
    photos, assets = {}, set()
    identities = {s["id"]:s.get("seed_id",s.get("beat_id",s["id"])) for s in plan["shots"]}
    w,h = (352,640) if preview else (576,1024)
    motion = {"camera_width":w,"camera_height":h,"steps":4,"sparsity":.75,"bridge_alpha":.15,
              "shift_video":6.0,"shift_audio":3.0,"cast_crops":{},"shots":{}}

    def still(key, prompt, refs=(), size=None, persistent=True, look=style):
        if persistent:
            assets.add(key)
        if key not in state["references"]:
            photos[key] = {"references":list(refs),"seed":seed_for(seed,"photo",identities.get(key,key)),
                           "prompt":f"{prompt} {look} No text, subtitles, graphic borders or watermarks."}
            if size:
                photos[key]["size"] = size
        return key

    def wardrobe_portrait(name,person,outfit):
        cut=person.get("wardrobe_sleeves",{}).get(outfit)
        composition=("One waist-up photograph, relaxed arms, neutral background. Show the clothing clearly.")
        if cut:
            length={"short":"short sleeves ending above the elbows","long":"long sleeves to the wrists",
                    "sleeveless":"sleeveless with both arms bare"}[cut]
            composition=(f"Stand with relaxed arms, {length}. Show the whole outfit from head to hips, "
                         "including both elbows and wrists, against a plain background.")
        return still(f"look_{tag(name)}_{digest(outfit)[:10]}",
                     f"Dress the person in image 1 in this exact outfit: {outfit}. Preserve the face, "
                     f"age and hair of image 1 exactly. {person['appearance']}. {composition}",
                     [person["portrait"]],[512,736])

    for name,p in people.items():
        still(p["portrait"],f"One head-and-shoulders casting photograph. {p['appearance']}. "
              "Full hairstyle and face visible. Relaxed closed lips, neutral expression, simple charcoal tee, "
              "softly lit plain warm gray background, front view.",size=[512,672])
        for side,key in p.get("views",{}).items():
            still(key,f"Single casting portrait photograph of the same person as image 1. {p['appearance']}. "
                  f"Turn the face and shoulders forty degrees toward the {side} edge of the picture. "
                  "Both eyes and mouth visible. Preserve facial structure, age, skin tone and hairstyle. "
                  "Plain gray shirt against a gray background. Relaxed closed lips.",[p["portrait"]],[512,672])
    for place,p in state["places"].items():
        still("set_"+tag(place),f"One establishing photograph of an empty {place}. {p['appearance']}. "
              "Show the layout and practical lighting clearly. Unoccupied, no people.")
    for prop,p in state["props"].items():
        if not p.get("physical"):
            still("prop_"+tag(prop),f"A single prop photograph, {p['appearance']}. Plain neutral backdrop.",
                  size=[512,512])
    for prop,p,pose in prop_photos.inventory(plan):
        ref = prop_photos.photo(prop,p,pose)
        if ref not in photos:
            still(ref,"A single realistic product photograph of the exact object in image 1. "
                  "Preserve its shape, components, proportions, orientation and visible state. "
                  +prop_photos.description(p,pose)+" Soft light, plain warm grey studio background. "
                  "Only the object, no hands, no people.",[prop_photos.reference(p,pose)],
                  size=[512,512],look="Photorealistic materials, precise edges.")
    groups = active_cast(plan["shots"])
    for i,shot in enumerate(plan["shots"]):
        roles = scene_order(plan,groups[i],shot)
        key = shot["id"]
        if authored and not shot.get("place"):
            # A free-form brief can supply a shared photographic look without a cast sheet.
            ref = still("scene_photo", "One live-action location photograph with the principal "
                        "subjects in their costumes and environment. " + shot["action"])
            motion["shots"][key] = {"cast": [], "references": [ref], "labels": ["scene appearance"]}
            continue
        location = "set_"+tag(shot["place"])
        setting = state["places"][shot["place"]]["appearance"]
        frames = (projections or {}).get(key,{}).get("projection",[])
        projected = bool(plan.get("follow_blender") and frames and shot["visible"])
        if shot.get("view") and not projected:
            view = shot["view"]
            key_view = f"{location}_view_{digest(view)[:10]}"
            if shot.get("countershot") or view.lower().startswith("wall only."):
                # The establishing prompt may contain a doorway behind the
                # listener. Feeding it here would put that door on both walls.
                location = still(key_view,f"One empty architectural film still of the {shot['place']}. "
                                 f"{view} The wall fills the frame behind the empty foreground. No people.")
                setting = view
            elif view.casefold().startswith("reverse angle"):
                # Feeding the opposite wall back into FLUX tends to reproduce that
                # wall behind both actors. Give a reverse its own background plate.
                location = still(key_view,f"Single empty architectural photograph. {view} "
                                 f"Set design for {shot['place']}. {setting} The camera sees only {view} No people.")
                setting = view
            else:
                location = still(key_view,
                                 f"Countershot in the same empty space as image 1. Relocate the camera. {view} "
                                 f"Keep the architectural materials, palette and lighting. {setting} No people.",
                                 [location])
                setting = f"{setting} This angle faces {view}"
        cast, labels = [], []
        marks = frames[0]["people"] if frames else {}
        for name in shot["visible"]:
            person = people[name]
            outfit = shot["wardrobe"][name]
            ref = person["portrait"]
            side = camera_view(person,marks.get(name,{}))
            if outfit:
                ref = wardrobe_portrait(name,person,outfit)
            if side!="front":
                angle = person["views"][side]
                if outfit:
                    ref = still(f"look_{tag(name)}_{side}_{digest(outfit)[:10]}",
                                f"One waist-up photograph of the person in image 1 facing screen {side}. "
                                f"Keep their exact face, angle and hair. Dress them like image 2. {outfit}. "
                                "Neutral background. Both eyes visible.",[angle,ref],[512,736])
                else:
                    ref = angle
            cast.append(ref)
            labels.append(f"{name}, {person['appearance']}. {outfit}")
        for prop,owner in shot["props"].items():
            p = state["props"][prop]
            pose = shot.get("objects",{}).get(prop,{}).get("start")
            cast.append(prop_photos.photo(prop,p,pose))
            if pose:
                owner = pose["holder"]
            holder = f" Held by {owner}." if owner in shot["visible"] else ""
            labels.append((prop_photos.description(p,pose) if pose else p["appearance"])+holder)
        for ref in cast:
            motion["cast_crops"][ref] = [0,0,1,1]
        if authored:
            # The exported cameras own composition. Only borrow the episode's photographs.
            motion["shots"][key] = {"cast": cast, "references": [location, *cast],
                                    "labels": [setting, *labels]}
            continue
        framing = CAMERAS[shot["camera"]]
        if len(shot["visible"])==1:
            side = roles.index(shot["visible"][0])%2
            gaze = "right" if side==0 else "left"
            if len(roles)==2 and shot.get("direction") and not shot.get("classic"):
                gaze = "left" if side==0 else "right"
            if explicit := re.search(r"\bgaze (left|right)\b",(shot.get("lens") or "").lower()):
                gaze = explicit[1]
            framing += (f", one person in a vertical composition, looking slightly to camera {gaze}, "
                        "both eyes and lips clear, space above head, natural three-quarter view")
            if shot.get("coverage"):
                gaze = "left" if side==0 else "right"
                framing = f"{CAMERAS[shot['camera']]}, candid three-quarter view, looking screen {gaze} at the other actor beyond camera, away from lens"
            if shot.get("countershot"):
                position = "right" if gaze=="left" else "left"
                framing += (f". Solo portrait. Face slightly {position} of center, eyes in the upper third. "
                            f"Turned slightly toward screen {gaze}, looking just beside the lens. "
                            "Keep the entire head inside the shot and the foreground clear")
        if shot.get("lens"):
            framing += ". "+re.sub(r"\boverhead\b","high angle from one side",shot["lens"],flags=re.I)
        occupants = ("Only "+", ".join(shot["visible"])+" in view." if shot["visible"] else "No people visible.")
        detail = shot["camera"]=="insert" and not shot["visible"] and not shot.get("classic")
        materials = style.replace("true skin texture, expressive eyes, ","")
        descriptions = " ".join(f"Image {j+2}: {label}." for j,label in enumerate(labels))
        if projected:
            prompt,setting = camera_layout(shot,frames,labels)
            still(key,prompt,[location,*cast],persistent=False)
            photos[key]["projected_layout"] = True
            framing = CAMERAS[shot["camera"]]+" from the staged camera"
        elif shot.get("coverage")=="pair":
            # The camera stays on the same side of the axis as the singles.
            order = sorted(range(2),key=lambda j:roles.index(shot["visible"][j]))
            right,left = order
            refs = [location,cast[left],cast[right],*cast[2:]]
            props = " ".join(f"Image {i+4} supplies {label}." for i,label in enumerate(labels[2:]))
            still(key,f"Two people in profile facing each other. "
                  f"On the LEFT facing right is image 2, {labels[left]}. "
                  f"On the RIGHT facing left is image 3, {labels[right]}. "
                  f"{props} {shot['opening']} Image 1 gives the room and light. "
                  "Both faces visible. Only these two people.",refs,persistent=False)
        elif shot.get("coverage")=="shoulder":
            edge = "left" if gaze=="left" else "right"
            listener = people[shot["partner"]]
            shoulder = listener["portrait"]
            outfit = shot["foreground"]
            if shot.get("costumes",{}).get(shot["partner"],listener["wardrobe"]):
                shoulder = wardrobe_portrait(shot["partner"],listener,outfit)
            pose = shot["opening"] if shot.get("performance") else "Lips relaxed, eyes attentive."
            still(key,f"Close over-the-shoulder portrait. Image 2 is the sharply focused subject. "
                  f"{descriptions} {pose} Show both eyes, chest up, looking slightly {edge} of camera. "
                  f"Only the blurred shoulder of image 3, {listener['appearance']} wearing {outfit}, "
                  f"in the bottom {edge} corner, facing away and mostly cropped out. "
                  "One visible face. Image 1 fills the background.",[location,*cast,shoulder],persistent=False)
        elif shot.get("coverage") in ("tight","angled") and not shot["props"]:
            pose = "Eyes lowered slightly. Frame ends at the shoulders." if shot["cue"]=="typing" else "Eyes attentive, lips relaxed."
            still(key,f"Single solo photographic portrait. {descriptions} {CAMERAS[shot['camera']]}. "
                  f"Subject alone, turned twenty degrees toward screen {gaze}, both eyes clearly visible. "
                  f"{pose} Clear foreground. Image 1 fills the entire background. One person only.",
                  [location,*cast],persistent=False)
        elif not shot.get("coverage") and len(shot["visible"])==1 and (shot.get("view") or "").lower().startswith("wall only."):
            # Return to the same portrait and wall when cutting back to this camera.
            still(key,f"Single close-up portrait photograph of one person. {descriptions} "
                  f"Gentle three-quarter view, camera slightly raised, looking slightly {gaze} of lens, both eyes visible, lips relaxed. "
                  f"Frame from shoulders to top of head. Only one face. Clear foreground. "
                  f"Image 1 is the entire softly defocused background. {setting} "
                  "Preserve the facial identity and clothing exactly.",[location,*cast],persistent=False)
            photos[key]["seed"] = seed_for(seed,"coverage",digest(location,cast,shot["camera"]))
        elif detail and not cast:
            # Keep the location's cast and wide layout out of object-only coverage.
            setting = "Tight detail, the photographed subject fills the frame"
            still(key,f"Close-up photograph. {shot['opening']} {framing}. {setting}. "
                  "Only the described detail and its immediate background. No people.",
                  persistent=False,look=materials)
        elif shot["camera"]=="insert" and not shot["visible"] and cast:
            if "overhead" in (shot.get("lens") or "").lower():
                setting = "High angle from one side, only the object and tabletop fill the entire frame. Empty edges."
            elif re.search(r"\bslides?\b.*\bacross\b",shot["action"],re.I):
                setting = "Angled down from one side. The tabletop fills every edge. The object rests between two hands."
            objects = " ".join(f"Image {j+1}: {label}." for j,label in enumerate(labels))
            motion_props = [o for n,o in shot.get("objects",{}).items() if n in shot["props"] and o["start"]!=o["end"]]
            opening = shot["opening"]
            if motion_props:
                obj = motion_props[0]
                opening = ("Held in one hand, just above the surface." if obj["start"]["holder"] else
                           "Resting on the surface, still untouched. Fingertips approach from the edge of frame.")
                room = state["places"][shot["place"]]
                setting = filmed_surface(room,shot["objects"])+" tabletop filling the frame, warm light, no faces."
            still(key,f"Cinematic macro close-up. {objects} {opening} {framing}. "
                  f"Match the entire object in each photograph, in exact detail. No faces. "
                  f"Defocused background in {shot['place']}. {setting}",cast,persistent=False)
        else:
            still(key,f"Film still. {framing}. {occupants} {shot['opening']} Image 1 supplies only the location "
                  f"and light. {setting} {descriptions} Match each person's exact face, hair and clothing. "
                  "One full-bleed frame, spontaneous dramatic moment, no montage.", [location,*cast],persistent=False)
        if not projected and shot.get("view") and shot["view"] in state["places"][shot["place"]].get("views",{}).values():
            photos[key]["custom_wall"] = True
        refs = " ".join(f"<Picture {j+1}> shows {label}." for j,label in enumerate(labels))
        start = timing["starts"][i]*2000
        end = start+timing["lengths"][i]*2000
        # The mix can continue over a listener. The dry camera stem stops at
        # this cut, even when H3 receives extra silent frames after the edit.
        lines = [dict(e,samples=min(e["samples"],end-e["at_sample"])) for e in events
                 if e["mode"]=="onscreen" and shot["visible"]==[e["speaker"]]
                 and start <= e["at_sample"] < end]
        take_seed = (retakes or {}).get(key,seed_for(seed,"motion",identities[key]))
        handles = {}
        if shot.get("speech_handles"):
            if not dialogue_model or not lines:
                raise ValueError(f"{key} needs native on-screen speech for handles")
            head = max(0,10-(lines[0]["at_sample"]-start)//2000)
            tail = max(0,8-max(0,end-lines[-1]["at_sample"]-lines[-1]["samples"])//2000)
            handles = {"head":head,"tail":tail,"edit_frames":timing["lengths"][i]}
            start -= head*2000
            end += tail*2000
        if dialogue_model and lines:
            prompt,locked,retry = dialogue_direction(shot,labels,setting,style,lines,start,end,key in guided)
            motion["shots"][key] = {"cast":cast,"seed":take_seed,"photo_frames":[0],"prompt":prompt,
                                    "speech_retry":retry, **handles,
                                    "model":"ref2va" if key in guided else dialogue_model,"locked_camera":locked}
            if key in guided and key in photo_retries and dialogue_model=="fl2va":
                # Build the same native prompt as --guide BEAT=off while
                # the original cut times, labels and camera are available.
                photo,static,_ = dialogue_direction(shot,labels,setting,style,lines,start,end,False)
                if static:
                    motion["shots"][key]["photo_retry"] = dict(model="fl2va",prompt=photo,locked_camera=True)
            continue
        dialogue = []
        for e in lines:
            tone = f" with {e['tone']}" if e["tone"] else ""
            dialogue.append(f'At {(e["at_sample"]-start)/48000:.2f}s {e["speaker"]} says{tone}, "{e["text"]}".')
        performance = (" ".join(dialogue)+" Match the supplied recording. Lips at rest in pauses."
                       if dialogue else "Silent reaction, mouth closed, nobody speaks.")
        prompt = (f"One continuous {framing}. {occupants} {refs} In {shot['place']}, {setting}. "
                  f"{shot['action']} {performance} Natural subtle breathing, blinking, no cuts, no writing. {style}")
        anchors = [0]
        lock = tripod_direction(shot)
        if detail and (lock or not cast):
            prompt = (f"One continuous {framing}. {lock} {occupants} {refs} "
                      f"In {shot['place']}, {setting}. {shot['action']} No cuts, no writing. {materials}")
        elif lock:
            prompt += "\n"+lock
            if len(shot["visible"])==1:
                # Reassert the composition within the cut (not H3's padding).
                # The dry performance still runs on the original speech clock.
                anchors.append(round((timing["lengths"][i]-1)*2/3))
        if detail and any(n in shot["props"] and o["start"]!=o["end"] for n,o in shot.get("objects",{}).items()):
            prompt = prompt.replace("No people visible.","Only the hands and props are visible. No faces.")
        motion["shots"][key] = {"cast":cast,"seed":take_seed,
                                "photo_frames":anchors,"prompt":prompt}
        if shot.get("end_frame_note","").casefold()=="same":
            # Use the opening photo again on the last *edited* frame. A new
            # photograph could change the object or its position on the set.
            last = timing["lengths"][i]-1
            anchors.append(last)
            if lock and last>=72:
                # H3 can invent a complete action between two identical
                # photos on a long hold. Guide it throughout the insert.
                intervals = (last+23)//24
                anchors[:] = [round(last*n/intervals) for n in range(intervals+1)]
                motion["shots"][key]["prompt"] += (
                    " Continuous photographic still life. Everything stays exactly as photographed, "
                    "untouched and motionless throughout. Only the ambient light subtly changes. "
                    "The frame stays empty of hands and people from start to finish.")
            motion["shots"][key].update(hold_opening=True,locked_camera=True)
        elif lock and shot["camera"]=="insert" and not shot["visible"]:
            motion["shots"][key]["locked_camera"] = True
    for key,identity in identities.items():
        if key!=identity:
            motion["shots"][key]["seed_id"] = identity
    return {"width":576,"height":1024,"shots":photos},motion,sorted(assets)


def recipes(plan, names, timing, seed, style):
    photos = {}
    people = {p["name"]:(f"person{i:02}",p["appearance"]) for i,p in enumerate(plan["people"],1)}
    locations = {p["name"]:(f"set{i:02}",p["appearance"]) for i,p in enumerate(plan["places"],1)}

    def photo(key, prompt, refs=(), size=None):
        photos[key] = {"references":list(refs),"seed":seed_for(seed,"photo",key),"prompt":f"{prompt} {style}"}
        if size:
            photos[key]["size"] = size

    for name,(key,appearance) in people.items():
        photo(key,f"Single casting photograph of {name}. {appearance}. Face and full hairstyle clearly visible, "
              "upper torso, relaxed closed mouth, simple background, no text or collage.",size=[512,704])
    for name,(key,appearance) in locations.items():
        photo(key,f"Wide interior or exterior location photograph of the empty {name}. {appearance}. "
              "Show the architecture, spatial relationships and practical objects, unoccupied, no people.")
    motion = {"camera_width":1280,"camera_height":704,"steps":4,"sparsity":.75,
              "bridge_alpha":.15,"shift_video":6.0,"shift_audio":3.0,
              "cast_crops":{key:[0,0,1,1] for key,_ in people.values()},"shots":{}}
    for i,(key,s) in enumerate(zip(names,plan["shots"],strict=True)):
        location,setting = locations[s["place"]]
        cast = [people[p][0] for p in s["visible"]]
        framing = CAMERAS[s["camera"]]
        if s["mode"] == "onscreen":
            framing = "single chest-up speaking shot, gentle three-quarter face, tilted lens, mouth unobstructed"
        layout = f"Image 1 establishes the layout, fixtures and light of {s['place']}. {setting}."
        identity = " ".join(f"Image {j+2} identifies {p}: {people[p][1]}." for j,p in enumerate(s["visible"]))
        occupants = ("The only visible people are "+", ".join(s["visible"])+".") if cast else "The camera sees no people."
        photo(key,f"One complete cinematic frame, {framing}. {s['opening']}. {occupants} {layout} {identity} "
              "Use the reference photos to stage this new camera angle. No printed words, borders, inset pictures or captions.",
              [location,*cast])
        refs = " ".join(f"{p} matches <Picture {j+1}>, {people[p][1]}." for j,p in enumerate(s["visible"]))
        if not refs:
            refs = "Preserve the scene and objects established in <Picture 1>."
        performance = "Visible mouths remain at rest; the shot plays without on-camera dialogue."
        if s["mode"] == "onscreen":
            onset = timing["speech_samples"][i]/48000 - timing["starts"][i]/24
            performance = (f"At {onset:.2f} seconds {s['speaker']} says \"{{line}}\" following the supplied recording. "
                           "Facial articulation follows the words. Keep the mouth quiet before and after the line.")
        prompt = (f"A single continuous {framing} in {s['place']}. {refs} {occupants} "
                  f"At the opening: {s['opening']}. During the take: {s['action']}. {performance} "
                  f"Keep subjects and props in their established positions as the action develops. {style} "
                  "Play action at natural speed through the edit, one camera angle, no titles, no captions.")
        motion["shots"][key] = {"cast":cast,"seed":seed_for(seed,"motion",key),"photo_frames":[0],"prompt":prompt}
    return {"width":896,"height":512,"shots":photos}, motion
