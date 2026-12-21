"""Use stage evidence for close-ups so instruments, hands and moving subjects stay on their marks."""
from takefive.screenplay import tag


def background(frame,place):
    visible = []
    for landmark,bounds in frame.get("walls",{}).items():
        if (len(bounds)!=4 or min(bounds[:2])>1 or max(bounds[:2])<0 or bounds[3]<.36
                or bounds[3]-bounds[2]<.055 or bounds[1]-bounds[0]<.04):
            continue
        side = (bounds[0]+bounds[1])/2
        visible.append(landmark+(" at left" if side<.37 else " at right" if side>.63 else " in back"))
    return ", ".join(visible) if visible else f"the unadorned section of {place} shown in the guide"


def arrival(c,world,frame,place):
    """A still describes only the destination. Mentioning the journey here often reproduces the origin."""
    mark=c["after"]["people"][c["actor"]]
    fixture=world["room"]["fixtures"][mark["station"]]
    target=fixture["appearance"]
    pose=frame["people"][c["actor"]]
    face,look=pose["face"],pose["look"]
    if look[2]-face[2]>.17:
        facing="Back of the person's head towards us, facing away from the camera."
    elif face[2]-look[2]>.17:
        facing="The person's face is visible from the front."
    else:
        facing="Side profile looking screen "+("left." if look[0]<face[0] else "right.")
    if mark["side"]=="outside":
        return ("Outdoor daylight, the actor entirely outside on the pavement beyond the open "+target+
                ". The camera remains indoors looking out. "+facing)
    return (f"Already well inside {place}, the person has reached the {target}. {facing} "
            f"Fixed landmarks in this framing: {background(frame,place)}.")


def single(shot,frame,picture,actor,place,cast):
    """A listener named in the prose is quite often added to a reverse single by the photo model."""
    name = shot["physical"]["actor"]
    subject = frame["people"][name]
    direction = "left" if subject["look"][0]<subject["face"][0] else "right"
    cam = shot["camera"]
    other = cam.get("partner")
    listener = "Alone in frame. The conversation partner is entirely offscreen."
    if other:
        listener = ("Only a narrow out-of-focus edge of the listener's shoulder and hair at the "
                    f"{direction} edge of frame. Back turned. Listener appearance: {cast[other]['description']}. "
                    "Their face is completely outside the frame.")
    # Keep the shot-dependent wardrobe, including changes later in the performance.
    ref = next((r for r in picture["references"] if r.startswith(("look_","face_"))),None)
    if not ref:
        return
    front = next(r for r in picture["references"] if r.startswith("blocking_"))
    picture["references"] = [front,ref]
    picture["prompt"] = (
        f"One visible face, the actor from image 2. {actor['description']}. "
        "Copy the real face, age, hairstyle, proportions and costume in image 2 precisely. "
        "Recreate the camera and silhouette of the stand-in in image 1 as a realistic live action film still. "
        f"The subject is turned just slightly toward screen {direction}, both eyes and lips clearly visible. "
        f"Looking a little to the {direction} of the lens in conversation. {listener} "
        f"Location: {place}. Behind the subject: {background(frame,place)}. Keep the low foreground surface in front of the actor. "
        "No background figures, crowds or passers-by. Preserve the visible walls. "
        "Soft practical illumination, cinematic 35mm color, shallow focus. No lettering or graphics.")


def heading(frame,name):
    point = frame["objects"].get(name)
    if not point or point[2]<=0:
        return ""
    return "on the left" if point[0]<.4 else "on the right" if point[0]>.6 else "near center"


def direction(clip,objects):
    name = clip["actor"]
    subject = clip["item"]
    target = clip["target"]
    kind = clip["op"]
    if kind=="take":
        return (f"The {subject} rests on the {clip['at']}, fully visible before contact. A single hand approaches.",
                f"{name}'s right hand wraps fingers around this one {subject} and lifts it away from the {clip['at']}.",
                f"The same {subject} is now in the hand clear of the surface. Leave the original spot empty.")
    if kind=="aim":
        return (f"The hand holds the {subject} a short distance from the {target}. Both are clearly visible.",
                f"The hand brings the {subject} towards the {target}, aims at it once, pauses and draws it back. "
                f"The {target} stays in place. The indicator on the {subject} briefly lights up at alignment.",
                f"The raised {subject} is still held. The separate {target} stays where it was.")
    if kind=="touch":
        return (f"The fingers pinch just the short edge of the {subject}, hovering well clear of the {target}. "
                "Show their two separate surfaces and a visible gap.",
                f"In one precise motion the hand lowers the {subject} flat onto the lit area of the stationary "
                f"{target}, pauses briefly as its light changes to green, then lifts the {subject} clear.",
                f"Fingers still holding the same {subject} above and apart from the {target}.")
    if kind=="place":
        return (f"One hand holds {subject}.",f"The hand sets {subject} down.",
                f"Only the {subject} on the surface as the fingers withdraw.")
    if kind=="give":
        return (f"{name} holds {subject}.",clip["action"],f"{target} now holds {subject}.")
    return (clip["action"],clip["action"],"Keep the final pose in the guide.")


def dress(stage,stills,motion,projections):
    world = stage["world"]
    photos = stills["shots"]
    for name,spec in world["objects"].items():
        key = "prop_"+tag(name)
        if key in photos:
            photos[key]["prompt"] = (
                f"Realistic product photo of ONE {name}, {spec['appearance']}. {spec['color']} "
                "with recognizable silhouette and realistic small functional details. Three-quarter view on "
                "a plain studio background. No hands or people. No typography or brand lettering.")
    for shot in stage["shots"]:
        key,c = shot["id"],shot["physical"]
        take = motion["shots"][key]
        picture = photos[key]
        final = photos.get("end_"+key)
        layout = "blocking_"+key
        place = shot["set"]
        frames = projections[key]["projection"]
        actor = stage["cast"][c["actor"]]
        clothes = shot.get("clothes",{}).get(c["actor"])
        if clothes:
            actor = dict(actor,description=actor["description"]+". Wearing "+clothes)
        if shot["camera"]["view"]!="insert":
            # The stand-in controls composition. Any entrance, window or shelf outside the frustum stays out.
            if shot["camera"].get("framing") in ("close","medium","shoulder") and c["metres"]<.1:
                company = {k:dict(person,description=person["description"]+". Wearing "+shot.get("clothes",{}).get(k,""))
                           for k,person in stage["cast"].items()}
                single(shot,frames[0],picture,actor,place,company)
            else:
                picture["prompt"] = (f"On location in {place}. "+picture["prompt"]+
                                     " Keep the pictured fixtures fixed. Natural materials. Match the reference clothes exactly.")
            if c["op"]=="enter":
                picture["prompt"] += (" We are INSIDE, looking out through the entrance. The actor is still "
                                      "outside the door, in exterior daylight with pavement behind.")
            elif c["op"]=="exit":
                picture["prompt"] += " The camera is inside looking toward the outside. Show the actor from behind."
            if c["metres"]>.1:
                take["cast"] = []
                cargo = [n for n,holder in shot["props"].items() if holder==c["actor"]]
                if cargo:
                    subject = cargo[0]
                    look = world["objects"][subject]["appearance"]
                    picture["prompt"] = (f"A {subject} ({look}) is clearly visible in the actor's RIGHT hand "
                                         "at waist height. Keep it visible between the fingers. "+picture["prompt"])
                take["prompt"] = (
                    "One continuous live-action camera take in the photographed room. "
                    f"Follow <Video 1> for the exact path, pace, body orientation and camera. {shot['script']} "
                    "Keep the same face, hair and outfit. Feet plant firmly, natural weight transfer. "
                    "Stationary shelves, counter, floor and walls. No cuts or transitions.")
                if cargo:
                    take["prompt"] += f" Carry the one {subject}, {look}, firmly in the right hand throughout the walk."
                if c.get("release"):
                    take["prompt"] += f" Set the {c['item']} down on the {c['at']} at the end."
                if c["op"] in ("enter","exit"):
                    take["prompt"] += " Only the hinged glass door swings. The frame remains fixed."
                destination=arrival(c,world,frames[-1],place)
                take["prompt"]+=" End pose: "+destination
                if final:
                    # Lead with the new composition. A doorway in the source photograph can otherwise
                    # reappear as an invented second doorway at the destination.
                    ref="blocking_end_"+key
                    identity=next((r for r in picture["references"] if r.startswith(("look_","face_"))),key)
                    final["references"]=[ref,identity if c["op"] in ("enter","exit") else key]
                    final["prompt"] = (
                        "Recreate image 1 as a live action film photograph. Match its camera, figures, pose and "
                        "background geometry exactly. "+destination+
                        f" Image 2 supplies ONLY the actor and clothing, {actor['description']}. "
                        "Photographic light, real materials. No duplicate people, lettering or diagrams.")
                    for other,face in frames[-1]["people"].items():
                        x,y,z = face["face"]
                        if other==c["actor"] or z<=0 or not (.04<x<.96 and 0<y<1):
                            continue
                        ref = next((r for r in photos if r.startswith("look_"+tag(other)+"_")),None)
                        if ref and ref not in final["references"] and len(final["references"])<4:
                            final["references"].append(ref)
                            final["prompt"] += (f" Image {len(final['references'])} supplies the second actor "
                                                f"at the {'left' if x<.5 else 'right'}, {stage['cast'][other]['description']}.")
                    if c.get("release"):
                        final["prompt"] += f" The same {c['item']} now rests on the {c['at']}."
                    if cargo and len(final["references"])<4:
                        final["references"].append("prop_"+tag(subject))
                        final["prompt"] += f" Image {len(final['references'])} supplies the one {subject}, {look}."
                        if not c.get("release"):
                            final["prompt"]+=f" The person is still holding it in their right hand."
            continue
        start,move,end = direction(c,world["objects"])
        entries = list(shot["props"])
        label = " ".join(f"Image {i+2} supplies the {n} {heading(frames[0],n)}, "
                         f"{world['objects'][n]['appearance']}." for i,n in enumerate(entries))
        form = "Overhead top down" if shot["camera"]["framing"]=="overhead" else "Side angle"
        hand = f"The hand belongs to {c['actor']}, {actor['description']}. Match skin tone and sleeve. "
        support = world["room"]["fixtures"].get(c["at"],{}).get("appearance",c["at"])
        picture["references"] = [layout,*["prop_"+tag(n) for n in entries]]
        picture["prompt"] = (
            f"{form} live-action film macro. Recreate image 1 with real objects and natural skin, "
            f"keeping its exact viewpoint, scale and relative positions. {label} {start} {hand}"
            f"Show only the objects, forearm and hand in this crop. No heads or portraits. Background is the "
            f"{support}. Soft practical lighting, cinematic color, believable scale. No captions.")
        if c["op"]=="aim" and c["target"] in frames[0]["objects"]:
            dst = frames[0]["objects"][c["target"]][0]
            src = frames[0]["objects"][c["item"]][0]
            aim = "right" if dst>src else "left"
            picture["prompt"] += (f" The working end of the {c['item']} points to screen {aim}, directly "
                                  f"at the {c['target']}. Show the emitter and the target in the same view.")
            move += f" A brief narrow red light from the working end falls on the {c['target']}."
        if final:
            final["prompt"] = (
                "Edit the real close-up in image 1 to the final hand position in image 2. "
                f"{end} Preserve object shape, size, color, the actual surface, skin tone and camera. "
                "No additional objects or hands, no text. Live action.")
            final["prompt"] += " ".join(f" Keep the {n} {world['objects'][n]['color']}." for n in entries)
            if c["op"] in ("take","place"):
                item=c["item"]
                # A two-image edit anchored on the opening often leaves the object on its original
                # support. Lead with the destination silhouette and give it an explicit screen side.
                prop=world["objects"][item]
                src,dst=heading(frames[0],item),heading(frames[-1],item)
                subject=f"one {item}, {prop['appearance']}"
                final["references"]=["blocking_end_"+key,"prop_"+tag(item),key]
                final["prompt"]=(
                    f"{form} live action film still. Recreate the camera and pose of image 1 precisely. "
                    f"Show {subject} {dst}. {end} {hand} Image 2 supplies the design of that single object. "
                    f"Image 3 supplies clothing, light and materials of the {support} only. "
                    "Preserve natural scale, exactly one object of that design. No captions.")
                if src and dst and src!=dst:
                    move+=f" The {item} starts {src} and travels all the way across to finish {dst}."
                    final["prompt"]+=f" The previous spot {src} is now bare."
        # Isolated object photos condition FLUX. Asking H3 to place them again can duplicate them.
        take.update(cast=[],locked_camera=True,prompt=(
            f"One unbroken live-action {form.lower()} close-up. Match <Video 1> motion and timing. "
            f"Locked tripod camera, no zoom or cuts. Keep the real {support} fixed. {start} {move} {end} "
            "Natural articulated fingers and wrist. Track each object continuously. No new people or text."))
