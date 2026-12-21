"""Use stage evidence for close-ups so instruments, hands and moving subjects stay on their marks."""
from takefive.screenplay import tag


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
        background = stage["sets"][shot["set"]]["description"]
        frames = projections[key]["projection"]
        if shot["camera"]["view"]!="insert":
            # The stand-in controls composition. Any entrance, window or shelf outside the frustum stays out.
            picture["prompt"] += (" Keep the pictured fixtures fixed to the room. Natural materials. "
                                   "Match the reference clothes exactly. "+background)
            if c["metres"]>.1:
                take["cast"] = []
                take["prompt"] = (
                    "One continuous live-action camera take in the photographed room. "
                    f"Follow <Video 1> for the exact path, pace, body orientation and camera. {shot['script']} "
                    "Keep the same face, hair and outfit. Feet plant firmly, natural weight transfer. "
                    "Stationary shelves, counter, floor and walls. No cuts or transitions.")
                if c.get("release"):
                    take["prompt"] += f" Set the {c['item']} down on the {c['at']} at the end."
                if c["op"] in ("enter","exit"):
                    take["prompt"] += " Only the hinged glass door swings. The frame remains fixed."
                if final:
                    final["prompt"] = (
                        "Photorealistic final view of one continuous walk. Image 1 supplies the real person, "
                        "outfit, architecture and light. Image 2 supplies the DIFFERENT camera and position "
                        "at the end of the movement. Match the viewpoint and composition of image 2 exactly. "
                        +shot["script"]+" "+background+" No duplicate people, lettering or diagrams.")
                    if c.get("release"):
                        final["prompt"] += f" The same {c['item']} now rests on the {c['at']}."
            continue
        actor = stage["cast"][c["actor"]]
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
        if final:
            final["prompt"] = (
                "Edit the real close-up in image 1 to the final hand position in image 2. "
                f"{end} Preserve object shape, size, color, the actual surface, skin tone and camera. "
                "No additional objects or hands, no text. Live action.")
        # Isolated object photos condition FLUX. Asking H3 to place them again can duplicate them.
        take.update(cast=[],locked_camera=True,prompt=(
            f"One unbroken live-action {form.lower()} close-up. Match <Video 1> motion and timing. "
            f"Locked tripod camera, no zoom or cuts. Keep the real {support} fixed. {start} {move} {end} "
            "Natural articulated fingers and wrist. Track each object continuously. No new people or text."))
