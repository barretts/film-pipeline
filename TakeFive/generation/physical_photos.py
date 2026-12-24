"""Use stage evidence for close-ups so instruments, hands and moving subjects stay on their marks."""
from takefive.screenplay import tag


def background(frame,place):
    visible = []
    for landmark,bounds in frame.get("walls",{}).items():
        if (len(bounds)!=4 or min(bounds[:2])>1 or max(bounds[:2])<0 or bounds[3]<.36
                or bounds[3]-bounds[2]<.055 or bounds[1]-bounds[0]<.04):
            continue
        side = (bounds[0]+bounds[1])/2
        if bounds[3]<.5 and bounds[2]<.12:
            visible.append(landmark+" low across the foreground")
        else:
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


def departure(c,world,frame,place,picture,actor):
    """A travelling shot starts at the last station, before its destination comes into view."""
    role=c["actor"]
    pose=frame["people"][role]
    dx=pose["look"][0]-pose["face"][0]
    if abs(dx)<.14:
        return
    refs=picture["references"]
    ref=next((i for i,r in enumerate(refs,1) if r.startswith(("look_"+tag(role)+"_","face_"+tag(role)))),None)
    if ref is None or not refs[0].startswith("blocking_"):
        return
    station=world["room"]["fixtures"][c["before"]["people"][role]["station"]]
    direction="right" if dx>0 else "left"
    picture["prompt"]=(
        f"Live-action film still inside {place}. Recreate image 1 exactly, including body size, "
        f"camera angle and background. The person is seen in side profile facing screen {direction}, "
        f"moving across the frame, parallel to the back wall. Behind the actor is the {station['appearance']}. "
        f"Place {background(frame,place)}. Copy the actor and outfit in image {ref}, {actor['description']}. "
        "Photographic textures, natural practical light. No lettering or graphics.")
    for index,r in enumerate(refs,1):
        if r.startswith("prop_"):
            picture["prompt"]+=f" Image {index} supplies the small object in the hand."


def foreground(frame,clip,world):
    """A counter cropped by the lower edge belongs in front of the actor, even in a close-up."""
    from takefive.choreography import SURFACES
    mark=clip["before"]["people"][clip["actor"]]
    fixture=world["room"]["fixtures"].get(mark.get("station"),{})
    if fixture.get("form") in SURFACES:
        name=fixture["appearance"]
        bounds=frame.get("walls",{}).get(name)
        if bounds and bounds[2]<.12 and bounds[3]>.045 and bounds[1]-bounds[0]>.12:
            return (f"Across the bottom edge in front of the actor is the same {name}. "
                    "Match its finish, color and height in image 1. ")
    return ""


def single(shot,frame,picture,actor,place,cast,surface=""):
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
    # Give a speaker a resting pose only when the voice clock leaves a beat
    # before their first word. This is a photo instruction, never a motion lock.
    rest=""
    if shot["physical"].get("op")=="say" and shot.get("dialogue"):
        from takefive.story_audio import FRAME
        starts=[line["at_sample"] for line in shot["dialogue"] if line["speaker"]==name]
        if starts and min(starts)>=(shot["start"]+3)*FRAME:
            rest="An attentive moment before speaking, lips gently together at rest. "
    front = next(r for r in picture["references"] if r.startswith("blocking_"))
    picture["references"] = [front,ref]
    picture["prompt"] = (
        f"One visible face, the actor from image 2. {actor['description']}. "
        "Copy the face, age, hairstyle, proportions, clothing, sleeves and collar in image 2 precisely. "
        "Recreate the camera and silhouette of the stand-in in image 1 as a realistic live action film still. "
        f"The subject is turned just slightly toward screen {direction}, both eyes and lips clearly visible. "
        f"Looking a little to the {direction} of the lens in conversation. {rest}{listener} "
        f"Location: {place}. {surface}Behind the subject: {background(frame,place)}. "
        "No background figures, crowds or passers-by. Preserve the visible walls. "
        "Soft practical illumination, cinematic 35mm color, shallow focus. No lettering or graphics.")


def heading(frame,name):
    point = frame["objects"].get(name)
    if not point or point[2]<=0:
        return ""
    return "on the left" if point[0]<.4 else "on the right" if point[0]>.6 else "near center"


def angle_note(frame):
    tilt=frame.get("tilt_deg",0)
    if abs(tilt)<1:
        return "Three-quarter view from one side, lens slightly above the action."
    return (f"Oblique three-quarter view from one side, camera tilted {'down' if tilt>0 else 'up'} "
            f"about {abs(round(tilt))} degrees. Level horizon.")


def upright(prop):
    size=prop["model"]["size"]
    return size[2]>1.2*max(size[:2]) and prop["use"]!="fixed"


def scale_note(name,prop,frame):
    """Use the projected size of the staged object even if its reference is a full-frame product shot."""
    if not upright(prop):
        return ""
    w,d,h=prop["model"]["size"]
    ratio=frame.get("prop_heights",{}).get(name)
    size=f"{h*100:g} cm tall and {w*100:g} cm wide"
    if .01<(ratio or 0)<1.0:
        size+=f", only {max(1,round(100*ratio))}% of frame height"
    note=f" The {name} is vertical with its top facing up, {size}."
    if h<.22 and max(w,d)<.1:
        note+=" It fits inside one hand, shorter than the length of an adult hand."
    return note


def flat_insert(clip,prop,frame,held,support):
    """Locate thin objects by their footprint. A product photo can fill the entire second reference."""
    item=clip["item"]
    box=frame.get("prop_bounds",{}).get(item)
    if not box:
        return ""
    width,depth,height=prop["model"]["size"]
    if height>.1*min(width,depth) or min(box)<0 or max(box)>1:
        return ""
    left,right,bottom,top=box
    span=round(100*(right-left))
    if not 2<=span<=95:
        return ""
    place=position(frame,item)
    cue=(f"Live action, match the entire field of image 1. The {item} occupies {span}% of frame width "
         f"and {max(1,round(100*(top-bottom)))}% of frame height, {place}. ")
    if held:
        body=frame.get("people",{}).get(clip["actor"],{})
        shoulders=[p[0] for p in body.get("shoulders",[]) if p[2]>0]
        edge=""
        if shoulders and (max(shoulders)<left or min(shoulders)>right):
            edge=" from screen "+("left" if max(shoulders)<left else "right")
        cue+=(f"A single hand reaches in{edge} and pinches the outer edge. "
              f"The {item} stays flat in one plane, its outline intact and edges straight. ")
    else:
        cue+=f"It lies flat on the {support}. "
    rear={name:bounds for name,bounds in frame.get("walls",{}).items()
          if name!=support and len(bounds)==4 and bounds[3]>.65 and bounds[3]-bounds[2]>.06}
    if rear:
        cue+="Keep the background fixed, "+background({"walls":rear},"the room")+". "
    return cue


def pickup_pose(frame,actor,item,hand):
    """Describe the end of a turn from this camera's view of the two shoulders."""
    body = frame.get("people",{}).get(actor,{})
    shoulders = body.get("shoulders",[])
    point = frame.get("objects",{}).get(item)
    if (not point or len(shoulders)!=2 or min(point[2],*(p[2] for p in shoulders))<=0 or
            abs(body.get("yaw_deg",180))>60 or point[2]>=min(p[2] for p in shoulders)):
        return ""
    offset = point[0]-(shoulders[0][0]+shoulders[1][0])/2
    side = "screen left" if offset<-.04 else "screen right" if offset>.04 else "center"
    return ("Three-quarter front view. Both shoulders and the front of the shirt are visible. "
            f"The {hand} elbow bends forward, the visible forearm connects to the hand holding the "
            f"{item} in front of the torso at {side}. The other arm hangs empty.")


def stocked_view(frame,picture,layout,look,prop,item,person,setting,held,*,hand="right",pose=""):
    # Use the surrounding rows as the reference for scale. An isolated product photo
    # here can fill the entire frame or leave a second object at the source.
    picture["references"]=[layout]+([look] if look else [])
    identity=" Image 2 supplies the person's clothing and likeness only." if look else ""
    mark=position(frame,item)
    state=(f"The person now holds exactly one {item} in the {hand} hand at {mark}. "
           "A small gap is visible where it came from."
           if held else f"One {item} is still on the shelf at {mark}, lined up in its row. "
                        "The person's hand is empty and has yet to reach it.")
    picture["prompt"]=(
        f"Natural live-action film still. {pose+' ' if pose and held else ''}{angle_note(frame)} Keep the exact composition and relative "
        f"sizes in image 1, showing one person beside {setting}. {person}{identity} "
        "Ordinary rows of small products, all the same size. The featured one is the same height and "
        f"width as its neighbors. {prop['appearance']}. {state}{scale_note(item,prop,frame)} "
        "Keep the shelving and person in the frame. No magnification, graphics or captions.")


def cover_state(name,prop,opened):
    cover="front cover" if prop["form"]=="book" else "lid"
    if not opened:
        return f"The {name} is fully closed with the {cover} flat against the base."
    inside=prop.get("contents","empty")
    if inside.casefold()=="empty":
        reveal="Plain unobstructed pages." if prop["form"]=="book" else "Completely empty lined interior, no contents."
    else:
        reveal=f"Visible inside is {inside}."
    return f"The {name} is wide open, its hinged {cover} upright along its far edge. {reveal}"


def hinge_view(frame,item):
    """Describe the hinge relative to its own front edge as seen through this lens."""
    axis=frame.get("hinges",{}).get(item)
    if not axis or min(axis["back"][2],axis["front"][2])<=0:
        return ""
    dx,dy=(axis["back"][i]-axis["front"][i] for i in (0,1))
    if abs(dx)<.025 or abs(dy)<.012:
        return ""
    x,y=("right","left") if dx>0 else ("left","right")
    a,b=("upper","lower") if dy>0 else ("lower","upper")
    return f"The front faces the {b} {y} corner. The hinge is on the {a} {x} edge. "


def supported_cover(key,clip,prop,frames,picture,final,support,person):
    """A static product shot can reverse the hinge and substitute a closed lid for an open one."""
    item=clip["item"]
    if clip["before"]["holders"][item]!=clip["at"]:
        return ""
    width,depth,height=prop["model"]["size"]
    for image,frame,prefix,opened in ((picture,frames[0],"blocking_",clip["op"]=="close"),
                                      (final,frames[-1],"blocking_end_",clip["op"]=="open")):
        image["references"]=[prefix+key]
        image["prompt"]=(
            f"Live-action film photograph of one {prop['appearance']}. {cover_state(item,prop,opened)} "
            f"{hinge_view(frame,item)}Keep exactly the camera, silhouette, scale and position in image 1. "
            f"{angle_note(frame)} The base is {100*width:g} by {100*depth:g} cm, {100*height:g} cm tall "
            f"when closed. Resting on {support}. Continuous bare surface to the lower edge. "
            "Both hands entirely out of frame. Realistic textures and soft shadows. No lettering.")
    shoulder=frames[0].get("people",{}).get(clip["actor"],{}).get("shoulders",[])
    edge=""
    if len(shoulder)==2 and shoulder[1][2]>0:
        edge=" from the "+screen_position(shoulder[1])
    return (hinge_view(frames[0],item)+f"One right hand enters{edge}, moves the cover and withdraws "
            f"the same way. {person} The foreground stays clear. Only one hand in the shot. ")


def wrists_cropped(frames,actor):
    """Require both animated wrists comfortably outside the crop in every sample."""
    for frame in frames:
        wrists=frame["people"][actor].get("wrists",[])
        if len(wrists)!=2 or any(z>0 and -.06<x<1.06 and -.06<y<1.06 for x,y,z in wrists):
            return False
    return bool(frames)


def continuity(shot,frames,picture,take,world):
    """Keep visible objects and the direction of attention across a cut to a speaking actor."""
    from takefive.acting import gaze_at_prop
    clip=shot["physical"]
    actor=clip["actor"]
    line=[]
    target=gaze_at_prop(clip,world["objects"])
    if target and not clip.get("gesture"):
        mark=target if target in frames[0].get("visible_props",{}) else "the point of attention just outside the crop"
        line.append(f"Follow the guide's head turn to look at {mark}, then return to the listener.")
    if clip["op"]=="say" and len(clip["before"]["people"])==2:
        eyes=[f["people"][actor] for f in frames]
        facing=[p["look"][0]-p["face"][0] for p in eyes]
        if min(facing)>.012 or max(facing)<-.012:
            side="left" if facing[0]<0 else "right"
            line.append(f"The listener stays just to screen {side} of the lens. Keep the speaker turned "
                        f"slightly toward screen {side}. Natural blinks and small head movements.")
    marks=frames[0].get("visible_props",{})
    owners=clip["before"]["holders"]
    if clip["op"]=="say" and wrists_cropped(frames,actor):
        held=[n for n,owner in owners.items() if owner==actor and
              (world["objects"][n]["use"]=="handheld" or n in clip.get("in_hand",()))]
        if held and all(n not in f.get("visible_props",{}) for f in frames for n in held):
            # Naming the cropped hands can make the photo model put empty
            # hands in the frame, silently undoing a pickup.
            picture["upper_chest_crop"]=True
            picture["prompt"]=("Tight head and shoulders portrait. The bottom edge cuts across the upper "
                               "chest. The face fills the top half as in image 1. "+picture["prompt"])
            line.append("Maintain the tight crop. Both hands stay outside the picture.")
    for name,point in sorted(marks.items(),key=lambda v:owners[v[0]]!=actor):
        prop=world["objects"][name]
        owner=owners[name]
        if ((prop["use"]=="carried" and name not in clip.get("in_hand",()))
                or owner in clip["before"]["people"] and owner!=actor):
            continue
        side="left" if name in clip["before"].get("opened",{}) else "right"
        pose=f"in the actor's {side} hand" if owner==actor else "resting on the "+owner
        where=position({"objects":marks},name)
        seen=f"One {prop['appearance']} {pose} at the {where} of the image."
        if name in clip["before"].get("opened",{}):
            state=cover_state(name,prop,clip["before"]["opened"][name])
            seen+=" "+state
            line.append(state)
        picture["prompt"]+=" "+seen
        if .08<point[0]<.92 and .06<point[1]<.94 and len(picture["references"])<3:
            picture["references"].append("prop_"+tag(name))
            picture["prompt"]+=f" Image {len(picture['references'])} gives its design. Keep the scale from image 1."
        if all(name in f.get("visible_props",{}) for f in frames):
            line.append(f"The {name}, {prop['appearance']}, stays {pose}.")
        break
    if line:
        for field in ("prompt","speech_retry"):
            if field in take:
                take[field]+=" "+" ".join(line)


def resting_prop(clip,frames,world,photos,picture,final):
    """Carry one prominent resting object through an insert about something else."""
    from takefive.choreography import SURFACES
    support=clip["at"]
    if world["room"]["fixtures"].get(support,{}).get("form") not in SURFACES:
        return ""
    marks=frames[0].get("visible_props",{})
    for name,point in sorted(marks.items(),key=lambda item:item[1][2]):
        ref="prop_"+tag(name)
        if ref not in photos or ref in picture["references"] or name in (clip["item"],clip["target"]):
            continue
        if any(clip[k]["holders"].get(name)!=support for k in ("before","after")):
            continue
        prop=world["objects"][name]
        if prop["use"]=="fixed" or not (.04<point[0]<.96 and .04<point[1]<.96):
            continue
        picture["references"].append(ref)
        pose="upright " if upright(prop) else ""
        def detail(frame):
            spot=screen_position(frame["visible_props"][name])
            words=f"One {pose}{name}, {prop['appearance']}, rests untouched on the {support} at {spot}."
            if name in clip["before"].get("opened",{}):
                words+=" "+cover_state(name,prop,clip["before"]["opened"][name])
            return words+scale_note(name,prop,frame)
        picture["prompt"]+=f" Image {len(picture['references'])} shows the design of this nearby item. "+detail(frames[0])
        if final and name in frames[-1].get("visible_props",{}):
            final["prompt"]+=" "+detail(frames[-1])
        return f" The {name} remains {pose}in place throughout."
    return ""


def position(frame,name):
    return screen_position(frame["objects"].get(name))


def screen_position(point):
    if not point or point[2]<=0:
        return ""
    x,y=point[:2]
    return (("lower " if y<.41 else "upper " if y>.59 else "middle ")+
            ("left" if x<.4 else "right" if x>.6 else "center"))


def pickup_start(clip,frame):
    """If the staged wrist is still out of reach, keep that empty space in the first photo."""
    if clip["op"]!="take" or clip.get("regrip"):
        return ""
    item=clip["item"]
    pickup=frame.get("pickup",{})
    if pickup.get("gap_m",0)<.18 or clip["before"]["holders"][item]!=clip["at"]:
        return ""
    wrist=pickup["wrist"]
    pos=frame["objects"].get(item)
    if not pos or min(pos[2],wrist[2])<=0:
        return ""
    # Two different depths can coincide in a photograph. Do not invent a visible gap there.
    if abs(wrist[0]-pos[0])<.19 and abs(wrist[1]-pos[1])<.16:
        return ""
    side="left" if pickup["hand"]=="L" else "right"
    place=screen_position(wrist)
    return (f"One {item} rests by itself on the {clip['at']} at {screen_position(pos)} with a contact shadow. "
            f"The only reaching {side} hand is still away at the {place} of the image. "
            f"Leave a clear strip of bare surface between the fingertips and the {item}. "
            "The foreground is empty.")


def transfer_distance(shot,frames):
    """Only a staged lift or release whose two visible marks differ can justify a retry."""
    from math import dist
    c=shot["physical"]
    if shot["camera"]["view"]!="insert" or c["op"] not in ("place","take","give") or len(frames)<2:
        return 0.
    points=[f["objects"].get(c["item"]) for f in (frames[0],frames[-1])]
    if any(not p or p[2]<=0 or min(p[:2])<0 or max(p[:2])>1 for p in points):
        return 0.
    return round(dist(points[0][:2],points[1][:2]),4)


def photo_difference(opening,ending):
    """Absolute RGB difference at a common size, one value per pixel."""
    import numpy as np
    from PIL import Image
    def image(path):
        with Image.open(path) as im:
            return np.asarray(im.convert("RGB").resize((180,320)),dtype=np.float32)
    return np.abs(image(opening)-image(ending)).mean(axis=2)


def compare_photos(looks,key):
    """Detect a copied photograph. A different photograph alone cannot verify the action."""
    diff=photo_difference(looks/(key+".png"),looks/("end_"+key+".png"))
    changed=float((diff>30).mean())
    # The shelf failure moved only the fingers (4.37% of the crop) and left the can in place.
    return dict(changed_area=round(changed,5),near_copy=changed<.05)


def color_footprint(path,hue,bounds,*,check_extra=False):
    """Measure one distinct color patch that overlaps the projected prop. Skip mixed scenes."""
    import numpy as np
    from PIL import Image,ImageDraw,ImageFilter
    with Image.open(path) as im:
        hsv=np.asarray(im.convert("RGB").resize((180,320)).convert("HSV"),np.int16)
    delta=np.abs(hsv[:,:,0]-hue)
    mask=(np.minimum(delta,256-delta)<12)&(hsv[:,:,1]>=104)&(hsv[:,:,2]>51)
    # Close pinholes in the print. Reject competing patches in clothes or stock.
    blob=Image.fromarray(mask.astype("uint8")).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    y,x=np.nonzero(np.asarray(blob))
    if len(x)<60:
        return
    left,right,bottom,top=bounds
    cx,cy=(left+right)/2,(bottom+top)/2

    def patch(mask):
        yy,xx=np.nonzero(mask)
        w,h=(int(xx.max()-xx.min())+1)/180,(int(yy.max()-yy.min())+1)/320
        mid=(xx.min()+xx.max()+1)/360,1-(yy.min()+yy.max()+1)/640
        return dict(width=round(w/(right-left),2),height=round(h/(top-bottom),2),
                    offset=round(float(np.hypot(mid[0]-cx,mid[1]-cy)),3),
                    fill=round(len(xx)/(w*h*180*320),2))

    def region(xx,yy,px,py,value):
        i=np.argmin((yy-py)**2+(xx-px)**2)
        ImageDraw.floodfill(blob,(int(xx[i]),int(yy[i])),value)
        return np.asarray(blob)==value

    point=(180*cx,320*(1-cy)) if check_extra else (np.median(x),np.median(y))
    keep=region(x,y,*point,2)
    if not keep[int((1-top)*320):int((1-bottom)*320),int(left*180):int(right*180)].any():
        return
    if keep.sum()>=.75*len(x):
        return patch(keep)
    if not check_extra or keep.sum()<.15*len(x):
        return
    # With one flat item on a support, a small accurate patch alongside a
    # second substantial patch can be a duplicated object. Ignore busy scenes.
    first=patch(keep)
    if (first["offset"]>.07 or first["fill"]<.3 or
            not all(.65<=first[k]<=1.35 for k in ("width","height"))):
        return
    yy,xx=np.nonzero(np.asarray(blob)==1)
    other=region(xx,yy,np.median(xx),np.median(yy),3)
    if keep.sum()+other.sum()<.93*len(x):
        return
    second=patch(other)
    if (second["offset"]>.12 and second["fill"]>=.3 and
            all(.65<=second[k]<=2 for k in ("width","height"))):
        return dict(first,extra=True)


def transfer_scale(looks,key,prop,box,*,check_extra=False):
    """Use the prop's own guide as a control before judging photographic scale."""
    import colorsys
    color=prop.get("model",{}).get("color","")
    if not box or min(box)<0 or max(box)>1 or min(box[1]-box[0],box[3]-box[2])<.035:
        return
    guide=looks/("blocking_"+key+".png")
    if not guide.is_file() or not isinstance(color,str) or len(color)!=6:
        return
    try:
        hue,saturation,value=colorsys.rgb_to_hsv(*bytes.fromhex(color))
    except (ValueError,TypeError):
        return
    if saturation<.5 or value<80:
        return
    control=color_footprint(guide,hue*255,box)
    if (not control or control["offset"]>.07 or
            not all(.65<=control[k]<=1.15 for k in ("width","height"))):
        return
    measured=color_footprint(looks/(key+".png"),hue*255,box,check_extra=check_extra)
    if measured:
        w,h=measured["width"],measured["height"]
        # Require substantial excess in both dimensions. An isolated color is
        # reason to compare photos. It cannot validate a hand interaction.
        return dict(measured,guide=control,oversize=min(w,h)>=1.35 and max(w,h)>=1.65 and measured["fill"]>=.25)


def resting_endpoint(clip):
    """Return the supported end of a transfer, never the hand-held one."""
    if clip.get("regrip") or not clip.get("at"):
        return
    step={"place":("ending","after"),"take":("opening","before")}.get(clip["op"])
    if step and clip.get(step[1],{}).get("holders",{}).get(clip["item"])==clip["at"]:
        return step[0]


def scale_candidate(key,clip,row,recipes):
    """Only consider a measured, supported endpoint with an untouched guide and product."""
    label=resting_endpoint(clip)
    observed=row.get("scale",{}).get(label,{})
    if (not label or "scale_retry" in row or row.get("original",{}).get("near_copy")
            or not (observed.get("oversize") or observed.get("extra"))):
        return
    end="end_"+key
    name=key if label=="opening" else end
    if (key in recipes and end in recipes and recipes[name].get("start_from_layout")
            and not any(recipes[n].get("import_sha256") for n in (key,end))):
        return label,name


def check_resting_sizes(project,runtime,stills,checks,report,render):
    """Try one different seed in isolation. Keep the original pair unless the match is clear."""
    import os
    import shutil
    from takefive.allowance import LimitReached
    from takefive.casting import read_json
    from takefive.finishing import checksum
    from takefive.production import staging
    from takefive.script import digest,dump
    manifest=project/"opening-takes.json"
    receipts=read_json(manifest)
    with staging(project) as trial:
        looks=trial/"looks"
        looks.mkdir()
        variants={}
        for key,(label,name,prop,box) in checks.items():
            spec=stills["shots"][name]
            variants[name]=dict(spec,seed=int(digest("transfer",spec["seed"])[:8],16))
            for ref in [*spec["references"],"end_"+key if name==key else key]:
                file=ref+".png"
                shutil.copyfile(project/"looks"/file,looks/file)
        dump(trial/"opening-frames.json",dict(stills,shots=variants))
        print("Comparing object size against Blender for",", ".join(variants),flush=True)
        try:
            render(trial,runtime,replacements=variants)
        except LimitReached as error:
            # Size review is optional. Continue with the existing images and
            # their visible warnings when the correction allowance runs out.
            print("Keeping original object photos.",error,flush=True)
            return
        attempts=read_json(trial/manifest.name)
        for key,(label,name,prop,box) in checks.items():
            row=report[key]
            original=row["scale"][label]
            candidate=transfer_scale(looks,name,prop,box,check_extra=True)
            pair=compare_photos(looks,key)
            # A duplicate can leave the stand-in exactly on its mark. Judge
            # a single replacement against the guide, not the leftover patch.
            tolerance=.05 if original.get("extra") else min(.07,original["offset"]+.01)
            used=bool(candidate and not candidate.get("extra") and not pair["near_copy"] and candidate["fill"]>=.3
                      and candidate["offset"]<=tolerance
                      and all(.75<=candidate[k]<=1.3 for k in ("width","height")))
            row["scale_retry"]=dict(photo=name,original=original,alternative=candidate,
                                    used=used,recipe=variants[name],first=receipts[name],second=attempts[name])
            if used:
                file=looks/(name+".png")
                if checksum(file)!=attempts[name]["sha256"]:
                    raise ValueError(f"Changed object photo during review of {name}")
                os.replace(file,project/"looks"/file.name)
                receipts[name]=attempts[name]
                row["scale"][label]=candidate
                row["selected"]=pair
        dump(trial/manifest.name,receipts)
        os.replace(trial/manifest.name,manifest)


def review_transfers(project,runtime,stage,stills,projections,protected,render):
    """One optional comparison per transfer. Preserve imports and hand-picked endpoints."""
    from takefive.casting import read_json
    from takefive.script import digest,dump
    report={}
    alternate={}
    recipes=stills["shots"]
    for shot in stage["shots"]:
        key=shot["id"]
        end="end_"+key
        if end not in recipes:
            continue
        distance=transfer_distance(shot,projections.get(key,{}).get("projection",[]))
        if distance<.12:
            continue
        first=compare_photos(project/"looks",key)
        report[key]=dict(item=shot["physical"]["item"],distance=distance,original=first,selected=first)
        spec=recipes[end]
        if (not first["near_copy"] or key in protected or spec.get("import_sha256")
                or recipes[key].get("import_sha256")):
            continue
        alternate[end]={**spec,"seed":int(digest("transfer",spec["seed"])[:8],16),
                        "prompt":"Image 1 sets the exact object position. Preserve that position. "+spec["prompt"]}
        print("Checking an alternate final pose for",key,"after an almost identical pair of photos.",flush=True)
    if alternate:
        before=read_json(project/"opening-takes.json")
        render(project,runtime,replacements=alternate)
        for end,recipe in alternate.items():
            key=end[4:]
            report[key].update(replaced=before[end],recipe=recipe,selected=compare_photos(project/"looks",key))
    checks={}
    clips={s["id"]:s["physical"] for s in stage["shots"] if s["id"] in report}
    for key,row in report.items():
        item=row["item"]
        prop=stage.get("world",{}).get("objects",{}).get(item,{})
        frames=projections[key]["projection"]
        for label,name,frame in (("opening",key,frames[0]),("ending","end_"+key,frames[-1])):
            box=frame.get("prop_bounds",{}).get(item)
            single=label==resting_endpoint(clips[key]) and recipes[name].get("start_from_layout")
            result=transfer_scale(project/"looks",name,prop,box,check_extra=single)
            if not result:
                continue
            row.setdefault("scale",{})[label]=result
        candidate=scale_candidate(key,clips[key],row,recipes)
        if candidate and key not in protected:
            label,name=candidate
            view=frames[0] if label=="opening" else frames[-1]
            checks[key]=(label,name,prop,view["prop_bounds"][item])
    if checks:
        check_resting_sizes(project,runtime,stills,checks,report,render)
    flags=[]
    for key,row in report.items():
        if row["selected"]["near_copy"]:
            flags.append(dict(shot=key,issue="The opening and ending are almost identical. Check object movement."))
        for label,result in row.get("scale",{}).items():
            if result.get("extra"):
                issue=f"Check the {label} photo for a possible second {row['item']} away from the Blender mark."
                print(key,issue,flush=True)
                flags.append(dict(shot=key,issue=issue))
            elif result["oversize"]:
                issue=(f"Check {row['item']} in the {label} photo. The color patch is {result['width']:.1f} times "
                       f"the width and {result['height']:.1f} times the height projected by Blender.")
                print(key,issue,flush=True)
                flags.append(dict(shot=key,issue=issue))
    if report:
        dump(project/"transfer-review.json",report)
    return flags


def direction(clip,objects):
    name = clip["actor"]
    subject = clip["item"]
    target = clip["target"]
    kind = clip["op"]
    if kind in ("open","close"):
        prop=objects[subject]
        opening=kind=="open"
        motion="lifts the front edge and swings the cover up and back" if opening else "lowers the raised cover gently shut"
        base=("The left palm holds the base still." if clip["before"]["holders"][subject]==name
              else f"The base stays motionless on the {clip['at']}.")
        return (cover_state(subject,prop,not opening)+" "+base,
                f"{name}'s right hand {motion} in one arc about the fixed rear hinge. "
                "The cover stays attached. Only the cover rotates. "+base,
                cover_state(subject,prop,opening)+" The right hand has withdrawn.")
    if kind=="take" and clip.get("regrip"):
        return (f"One hand is already holding the {subject}.",
                f"{clip['action']}. The fingers tighten around the same {subject} and raise it slightly.",
                f"The same hand keeps its hold on the {subject} throughout.")
    if kind=="take":
        side="left" if subject in clip.get("before",{}).get("opened",{}) else "right"
        return (f"The {subject} rests on the {clip['at']}, fully visible before contact. A single hand approaches.",
                f"{name}'s {side} hand wraps fingers around this one {subject} and lifts it away from the {clip['at']}.",
                f"The same {subject} is now in the hand clear of the surface. Leave the original spot empty.")
    if kind=="aim":
        return (f"The hand holds the {subject} a short distance from the {target}. Both are clearly visible.",
                f"The hand brings the {subject} towards the {target}, aims at it once, pauses and draws it back. "
                f"The {target} stays in place. The indicator on the {subject} briefly lights up at alignment.",
                f"The raised {subject} is still held. The separate {target} stays where it was.")
    if kind=="press" and target in objects:
        return (f"The hand holds the {subject} upright, working face down, clear of the stationary {target}.",
                f"Move the {subject} over the {target}, press the base straight down firmly against its "
                f"surface once, then lift straight back up. Keep the {target} flat and motionless.",
                f"The {subject} is raised in the hand again, visibly clear of the {target}.")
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
        return (f"Only {name} holds the {subject}. The hand of {target} is empty.",
                f"{name} offers the {subject} to {target}. Both briefly touch the same object, "
                f"then the giving fingers release and withdraw empty.",
                f"Only {target} now holds the {subject}.")
    return (clip["action"],clip["action"],"Keep the final pose in the guide.")


def carrying_side(frames,subject,actor):
    """Allow an intervening occlusion only if both visible ends and the 3D path agree."""
    positions=[]
    hidden=False
    for index,frame in enumerate(frames):
        point=frame.get("visible_props",{}).get(subject)
        if not point and 0<index<len(frames)-1:
            point=frame.get("objects",{}).get(subject)
            hidden=True
        if not point:
            return ""
        positions.append(point[0]-frame["people"][actor]["face"][0])
    if positions and (min(positions)>.06 or max(positions)<-.06):
        side="right" if positions[0]>0 else "left"
        if hidden:
            return f" The {subject} is on screen {side} of the body at both ends of the shot."
        return f" The {subject} stays on screen {side} of the body, visible beside the hip."
    return ""


def doorway_reference(entrances,shot,frame,world,picture):
    """Reuse the filmed entrance when the same doorway is in this camera's view."""
    c=shot["physical"]
    if c["op"] not in ("enter","exit"):
        return
    fixture=world["room"]["fixtures"][c["at"]]
    mark=fixture.get("label") or fixture["appearance"]
    bounds=frame.get("walls",{}).get(mark)
    if not bounds or bounds[1]-bounds[0]<.10:
        return
    door=shot["set"],c["at"]
    if c["op"]=="enter":
        entrances[door]=shot["id"]
        return
    prior=entrances.get(door)
    refs=picture["references"]
    if not prior or prior in refs or len(refs)>=4:
        return
    refs.append(prior)
    center=(bounds[0]+bounds[1])*.5
    location="left" if center<.37 else "right" if center>.63 else "center"
    picture["prompt"]=(
        f"At {location} in image 1 is the same entrance as in image {len(refs)}. "
        "Reproduce only its architecture, the frame, handle and clear glass with daylight beyond. "
        "All people and their poses come from image 1. "+picture["prompt"])


def exit_grip(key,clip,frames,subject,prop,final,take,destination):
    """A headshot cannot describe which forearm is visible from behind. Reuse the filmed grip."""
    actor=clip["actor"]
    side=carrying_side(frames,subject,actor)
    if not side or clip.get("door_hand")!="L" or clip.get("release") or len(final["references"])!=2:
        return False
    for frame in (frames[0],frames[-1]):
        face=frame["people"][actor]
        if face["look"][2]-face["face"][2]<.12:
            return False
    item=prop["appearance"]
    final["references"]=["blocking_end_"+key,key]
    final["prompt"]=(
        f"Live action. A three-quarter rear view of the person walking away. {side.strip()} "
        f"The right elbow, right wrist and right fingers visibly connect to the single {subject}, {item}. "
        "Left arm empty at the opposite side. Recreate image 1 with exactly its pose and camera. "
        f"{destination} Match the hair, clothing and the grip in image 2. Use only the doorway and "
        "outdoor surroundings in image 1. Natural daylight. No captions or diagrams. "
        +angle_note(frames[-1])+scale_note(subject,prop,frames[-1]))
    moment=round(100*clip["contact"])
    take["prompt"]=(
        f"Continuous rear tracking view. {actor} walks away. The right arm stays bent at the same angle "
        f"holding one {item}.{side} The free left arm reaches out, pushes the door at {moment}% of "
        "the walk and swings back. The door starts closed and swings only on contact. "
        "No change of hands. "+take["prompt"])
    return True


def product_references(world,photos):
    """Keep the selected mesh authoritative in both the product still and the action."""
    from takefive.prop_photos import catalog, model_reference
    objects = dict(world["objects"])
    for name,spec in world["objects"].items():
        key = "prop_"+tag(name)
        model = spec["model"]
        if model.get("asset"):
            title = catalog().prop(model["asset"])["name"]
            # A swatch describes one material. Applying it to the whole model
            # can turn a contrasting tag, handle or trim into the same material.
            label = f"{title}, matching the supplied object's silhouette and individual colors"
            objects[name] = dict(spec,appearance=label,asset_title=title)
            if key in photos:
                notes=spec.get("appearance")
                photos[key].update(references=[model_reference(model)],prompt=(
                    f"Studio photograph of the single {title} in image 1. Match the exact colors of the different "
                    "parts separately. Preserve the shape, thin edges, proportions, attachments, component count "
                    "and camera. Give each surface a realistic texture. Plain neutral background, no hands or lettering."
                    +(f" Surface notes for the materials and markings only, {notes}" if notes else "")))
            continue
        if key in photos:
            photos[key]["prompt"] = (
                f"Realistic product photo of ONE {name}, {spec['appearance']}. {spec['color']} "
                "with recognizable silhouette and realistic small functional details. Three-quarter view on "
                "a plain studio background. No hands or people. No typography or brand lettering.")
            if "lid_angle" in spec["model"]:
                photos[key]["prompt"]+=" "+cover_state(name,spec,False)
    return dict(world,objects=objects)


def held_detail(shot,frame,prop,support,phase):
    """An insert shows one owner at a time. The other hand joins during the actual transfer."""
    c=shot["physical"]
    if c["op"]!="give" and not c.get("regrip"):
        return ""
    item=c["item"]
    title=prop.get("asset_title")
    bounds=frame.get("prop_bounds",{}).get(item)
    if (not title or not bounds or item not in frame.get("visible_props",{})
            or not position(frame,item) or not 0<=bounds[0]<bounds[1]<=1):
        return ""
    person=c[phase]["holders"][item]
    outfit=shot.get("clothes",{}).get(person)
    people=frame["people"]
    if not outfit or person not in people:
        return ""
    for actor in people.values():
        x,y,z=actor["face"]
        if z>0 and 0<x<1 and 0<y<1:
            return ""
    entry=people[person]["face"][0]
    side="left" if entry<0 else "right" if entry>1 else ""
    arm=f"One hand enters from the {side} edge" if side else "One visible hand"
    width=round((bounds[1]-bounds[0])*100)
    return (f"Photoreal live-action detail. {arm}, sleeve of a {outfit}. The fingers grip the single {title} "
            f"at {position(frame,item)}. It spans about {width} percent of the picture width. "
            "Keep the exact viewpoint, pose and scale of image 1. Image 2 shows the design and colors of the "
            f"object in the hand. The whole object is above the surface. Background only, {support}. "
            "No other copy, no faces or text. "+angle_note(frame))


def dress(stage,stills,motion,projections):
    from takefive.choreography import DISPLAYS
    from takefive.script import digest
    photos = stills["shots"]
    world = product_references(stage["world"],photos)
    entrances={}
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
                single(shot,frames[0],picture,actor,place,company,foreground(frames[0],c,world))
                continuity(shot,frames,picture,take,world)
            else:
                picture["prompt"] = (f"On location in {place}. "+picture["prompt"]+
                                     " Keep the pictured fixtures fixed. Natural materials. Match the reference clothes exactly.")
            if c["op"]=="enter":
                picture["prompt"] += (" We are INSIDE, looking out through the entrance. The actor is still "
                                      "outside the door, in exterior daylight with pavement behind.")
            elif c["op"]=="exit":
                picture["prompt"] += " The camera is inside looking toward the outside. Show the actor from behind."
            doorway_reference(entrances,shot,frames[0],world,picture)
            view_note=angle_note(frames[0])
            if c["metres"]<=.1:
                for field in ("prompt","speech_retry"):
                    if field in take:
                        take[field]+=" "+view_note
            if c["metres"]>.1:
                take["cast"] = []
                if c["op"] in ("carry","walk") and len(shot["actors"])<=2:
                    departure(c,world,frames[0],place,picture,actor)
                cargo = [n for n,holder in shot["props"].items() if holder==c["actor"]]
                if cargo:
                    subject = cargo[0]
                    look = world["objects"][subject]["appearance"]
                    side=carrying_side(frames,subject,c["actor"]) if c["op"]=="exit" else ""
                    picture["prompt"] = (f"One {subject} ({look}) is clearly visible in the actor's RIGHT hand "
                                         f"at waist height. Keep it visible between the fingers.{side} "+picture["prompt"])
                    picture["prompt"]+=scale_note(subject,world["objects"][subject],frames[0])
                take["prompt"] = (
                    "One continuous live-action camera take in the photographed room. "
                    f"Follow <Video 1> for the exact path, pace, body orientation and camera. {shot['script']} "
                    "Keep the same face, hair and outfit. Feet plant firmly, natural weight transfer. "
                    "Stationary shelves, counter, floor and walls. No cuts or transitions.")
                if cargo:
                    take["prompt"] += f" Carry the one {subject}, {look}, firmly in the right hand throughout the walk."+side
                if c.get("door_hand")=="L":
                    take["prompt"]+=" The free left hand presses the door open, then lets go."
                if c.get("release"):
                    take["prompt"] += f" Set the {c['item']} down on the {c['at']} at the end."
                take["prompt"]+=" "+view_note
                if cargo and upright(world["objects"][subject]):
                    take["prompt"]+=f" The small {subject} stays vertical throughout, top facing up."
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
                        final["prompt"] += (f" The same {c['item']} now rests on the {c['at']}. Both hands are "
                                           "empty, relaxed near the body, clear of the equipment.")
                    final["prompt"]+=" "+angle_note(frames[-1])
                    if (cargo and c["op"]=="exit" and
                            exit_grip(key,c,frames,subject,world["objects"][subject],final,take,destination)):
                        picture["prompt"]+=" "+view_note
                        continue
                    if cargo and len(final["references"])<4:
                        final["references"].append("prop_"+tag(subject))
                        final["prompt"] += f" Image {len(final['references'])} supplies the one {subject}, {look}."
                        final["prompt"]+=scale_note(subject,world["objects"][subject],frames[-1])
                        if not c.get("release"):
                            final["prompt"]+=f" The person is still holding it in their right hand."+side
            picture["prompt"]+=" "+view_note
            continue
        start,move,end = direction(c,world["objects"])
        fixture=world["room"]["fixtures"].get(c["at"],{})
        if fixture and fixture.get("form") not in DISPLAYS and (separated:=pickup_start(c,frames[0])):
            start=separated
            move=f"Reach in and touch the {c['item']} at {round(100*c['contact'])}% of the shot. "+move
        entries = list(shot["props"])
        label = " ".join(f"Image {i+2} supplies the {n} {heading(frames[0],n)}, "
                         f"{world['objects'][n]['appearance']}." for i,n in enumerate(entries))
        form = angle_note(frames[0])
        hand = f"The hand belongs to {c['actor']}, {actor['description']}. Match skin tone and sleeve. "
        if c["op"]=="give":
            recipient=c["target"]
            costume=shot.get("clothes",{}).get(recipient,"")
            receiving=f"{recipient}, {stage['cast'][recipient]['description']}. {costume}"
            hand=(f"Giving hand at {position(frames[0],c['item'])} belongs to {c['actor']}, {actor['description']}. "
                  f"Receiving hand belongs to {receiving}. Keep the sleeves distinct.")
            move+=" "+hand
        support = fixture.get("appearance",c["at"])
        picture["references"] = [layout,*["prop_"+tag(n) for n in entries]]
        picture["prompt"] = (
            f"{form} Live-action film still. Recreate image 1 with real objects and natural skin, "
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
            # The palette swatch may be the color of a logo, trim or a secondary material.
            for n in entries:
                final["prompt"] += f" Keep the {n} unchanged ({world['objects'][n]['appearance']})."
            if c["op"] in ("open","close"):
                item=c["item"]
                prop=world["objects"][item]
                # The silhouette of the animated cover in the last guide has priority
                # over a static product reference, which is photographed closed.
                final["references"]=["blocking_end_"+key,key]
                final["prompt"]=(
                    f"{end} Recreate the exact final pose in image 1 as a photograph from that same angle. "
                    f"One {prop['appearance']}. Image 2 supplies only the materials and finish. "
                    f"Keep the {support}, base size, orientation and perspective fixed. {form} No text.")
                move=supported_cover(key,c,prop,frames,picture,final,support,hand)+move
            if c["op"]=="give":
                item=c["item"]
                final["references"]=["blocking_end_"+key,"prop_"+tag(item)]
                final["prompt"]=(
                    f"{form} Recreate the exact final pose in image 1 in live action. Image 2 supplies the "
                    f"only {item}. One hand belonging to {receiving} grips the {item} at "
                    f"{position(frames[-1],item)}. The giving hand has withdrawn. Keep the {support} fixed. "
                    "Match the viewpoint and scale in image 1. No faces or captions.")
            if c["op"] in ("take","place") and not c.get("regrip"):
                item=c["item"]
                # A two-image edit anchored on the opening often leaves the object on its original
                # support. Lead with the destination silhouette and give it an explicit screen side.
                prop=world["objects"][item]
                src,dst=position(frames[0],item),position(frames[-1],item)
                subject=f"one {item}, {prop['appearance']}"
                # An image of the actor's original grip tends to overpower the staged release.
                # Condition on the final Blender view and the identity of the product only.
                final["references"]=["blocking_end_"+key,"prop_"+tag(item)]
                side="left" if item in c["before"].get("opened",{}) else "right"
                state=(f"One {side} hand visibly grips {subject} in the {dst} of the frame. "
                       f"The hand has lifted it well above and away from the {support}. {hand}"
                       if c["op"]=="take" else
                       f"An unobstructed view of {subject} resting alone on the {support} at {dst}. "
                       "The entire surface around it is empty, with both hands clear and out of frame.")
                final["prompt"]=(
                    f"{form} Live action film. {state} Recreate the framing and background "
                    "of image 1 with real materials, keeping exactly its camera and positions. Image 2 is the "
                    "product reference. Only one object of that design. Natural light. No faces, captions or diagrams.")
                taking=c["op"]=="take"
                for image,view,held in ((picture,frames[0],not taking),(final,frames[-1],taking)):
                    cue=flat_insert(c,prop,view,held,support)
                    if cue:
                        image["prompt"]=cue+image["prompt"]
                        if len(entries)==1 and fixture.get("form") not in DISPLAYS:
                            # The projected footprint is reliable here. A product reference
                            # covering most of its own photograph can otherwise fill the shot.
                            image["start_from_layout"]=True
                if src and dst and src!=dst:
                    move+=f" The {item} starts at {src} and travels to finish at {dst}."
                    final["prompt"]+=f" The previous spot at {src} is now bare."
        if len(entries)==1 and entries[0]==c["item"]:
            prop=world["objects"][c["item"]]
            picture["prompt"]=held_detail(shot,frames[0],prop,support,"before") or picture["prompt"]
            if final and c["op"]=="give":
                final["prompt"]=held_detail(shot,frames[-1],prop,support,"after") or final["prompt"]
        for n in entries:
            prop=world["objects"][n]
            picture["prompt"]+=scale_note(n,prop,frames[0])
            if final:
                final["prompt"]+=scale_note(n,prop,frames[-1])
            if upright(prop):
                move+=f" The {n} stays vertical, top up, at its original small size. No tipping or rolling."
        if c["op"]=="take" and not c.get("regrip") and fixture.get("form") in DISPLAYS:
            outfit=shot.get("outfit_names",{}).get(c["actor"],clothes)
            look=f"look_{tag(c['actor'])}_{digest(outfit)[:10]}"
            earlier=list(photos)[:list(photos).index(key)]
            if look not in earlier:
                look=next((r for r in earlier if r.startswith("look_"+tag(c["actor"])+"_")),None)
            hand = "left" if c["item"] in c["before"].get("opened",{}) else "right"
            pose = pickup_pose(frames[-1],c["actor"],c["item"],hand)
            move=(f"Approach with the empty {hand} hand. Keep the {c['item']} on the shelf until "
                  f"the fingers touch it at {round(100*c['contact'])}% of the shot. "+move)
            if pose:
                move+=" Finish the turn with the object continuously visible. "+pose
            for endpoint,image,frame in ((False,picture,frames[0]),(True,final,frames[-1])):
                if image:
                    stocked_view(frame,image,("blocking_end_" if endpoint else "blocking_")+key,
                                 look,world["objects"][c["item"]],c["item"],actor["description"],support,endpoint,
                                 hand=hand,pose=pose)
        move+=resting_prop(c,frames,world,photos,picture,final)
        # Isolated object photos condition FLUX. Asking H3 to place them again can duplicate them.
        take.update(cast=[],locked_camera=True,prompt=(
            f"One unbroken live-action film shot. {form} Match <Video 1> motion and timing. "
            f"Locked tripod camera, no zoom or cuts. Keep the real {support} fixed. {start} {move} {end} "
            "Natural articulated fingers and wrist. Track each object continuously. No new people or text."))
