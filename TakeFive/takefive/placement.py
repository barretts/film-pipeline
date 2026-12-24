"""Resolve room-local supports in metres before a Blender or inference job is started."""

from math import cos, radians, sin

from .prop_library import catalog, DOCKS, family


def rotate(pair, degrees):
    x, y = pair
    a = radians(degrees)
    return [round(x*cos(a) - y*sin(a), 7), round(x*sin(a) + y*cos(a), 7)]


def model(prop, key):
    db = catalog()
    size = prop.get("size_cm")
    original = prop.get("size_asset", key)
    if size and original != key and key in family(original):
        # Keep the matched pair on the same scale. Opening a lid changes its bounds.
        size = [s*n/b for s,n,b in zip(size, db.get(key)["size_cm"], db.get(original)["size_cm"])]
    return db.model(key, size)


def support(label, room, props, physical, name):
    host = room["furniture"].get(label)
    if host:
        return host, catalog().model(host["asset"])
    if label not in physical or physical[label]["place"] != name:
        raise ValueError(f"No support '{label}' in {name}. Choose one of {', '.join(room['furniture'])} or place a tray first.")
    pose = physical[label]
    return pose, model(props[label], pose["asset"])


def overlaps(a, b, gap=.008):
    x,y,w,d = a
    u,v,s,t = b
    return abs(x-u) < (w+s)/2 + gap and abs(y-v) < (d+t)/2 + gap


def footprint(pose, item):
    w,d = item["size"][:2]
    if pose["turn"] % 180:
        w,d = d,w
    return [*pose["slot"], w, d]


def slots(w, d, width, depth, side, exact):
    """Try the requested slot, then at most one deterministic packing pass."""
    dx,dy = max(0, (width-w)/2), max(0, (depth-d)/2)
    left = min(.36, dx * .81)
    first = {"left":(-left,0.),"right":(left,0.),"center":(0.,0.),
             "front":(0.,-dy*.85),"back":(0.,dy*.85)}[side]
    yield first
    if not exact:
        for y in (0., -.54*dy, .54*dy, -.98*dy, .98*dy):
            for x in (0., -.28*dx, .28*dx, -.55*dx, .55*dx, -.8*dx, .8*dx, -.98*dx, .98*dx):
                if (x,y) != first:
                    yield x,y


def rest(name, key, source, place, state, physical, location, *, exact=False,
         previous=None, motion=None):
    room = state["places"][place]
    props = state["props"]
    label, surface, side = (location[k] for k in ("support","surface","side"))
    target, host = support(label, room, props, physical, place)
    item = model(props[name], key)
    point = label + "." + surface
    if surface not in host["surfaces"]:
        raise ValueError(f"{name} needs a valid surface on {label}. Available in {place}: {', '.join(host['surfaces'])}")
    if surface == "dock" and DOCKS.get(host["asset"]) != key:
        raise ValueError(f"{point} is reserved for {DOCKS.get(host['asset'])}, not {name}")
    zmax = host["clearance"].get(surface)
    if zmax and zmax < item["size"][2]:
        raise ValueError(f"{name} is too tall for {point} ({zmax*100:g} cm clearance)")
    cx,cy,cz,width,depth = host["surfaces"][surface]
    taken = {}
    heights = {}
    for other, pose in physical.items():
        if other == name or pose["place"] != place or pose.get("support") != label or pose.get("surface") != surface:
            continue
        occupant = model(props[other], pose["asset"])
        taken[other] = footprint(pose,occupant)
        heights[other] = occupant["size"][2]
    for turn in ([previous["turn"]] if previous else [0] if surface=="dock" else [0,90]):
        w,d = item["size"][:2]
        if turn % 180:
            w,d = d,w
        if w>width+.00001 or d>depth+.00001:
            continue
        candidates = slots(w, d, width, depth, side, exact)
        if taken and not exact and not previous and side=="center":
            # Prefer a free slot behind shorter objects in the room's wide view.
            # Compare in room coordinates, including on a rotated dining table.
            angle = target.get("angle",0)
            def obscures(slot):
                x,y = rotate(slot,angle)
                for other,(u,v,ow,od) in taken.items():
                    a,b = rotate([u,v],angle)
                    span = (d+od if angle%180 else w+ow)/2
                    if abs(x-a)<span and (heights[other]-item["size"][2])*(y-b)>0:
                        return True
                return False
            candidates = sorted(candidates,key=obscures)
        if previous:
            x,y = previous["slot"]
            if motion == "slide":
                reach = (depth-d)/2
                if reach < .015:
                    raise ValueError(f"No space to slide {name} on {point}")
                y = (-1 if y >= -.1*reach else 1) * min(.22, .94*reach)
            elif previous["asset"] != key:
                old = model(props[name], previous["asset"])["anchors"].get("base",[0,0])
                new = item["anchors"].get("base",[0,0])
                dx,dy = rotate([old[0]-new[0], old[1]-new[1]],turn)
                x,y = x+dx,y+dy
            candidates = [(x,y)]
        if surface == "dock":
            dock = item["anchors"]["dock"]
            candidates = [(-dock[0], -dock[1])]
            cz -= dock[2]
        for x,y in candidates:
            if abs(x)+w/2>width/2+.00001 or abs(y)+d/2>depth/2+.00001:
                continue
            swept = [x,y,w,d]
            if motion == "slide":
                old_y = previous["slot"][1]
                swept = [x,(old_y+y)/2,w,d+abs(y-old_y)]
            if any(overlaps(swept,b) for b in taken.values()):
                continue
            tx,ty,tz = target.get("xyz", [0,0,0])
            angle = target.get("angle",0)
            u,v = rotate([cx+x,cy+y],angle)
            return dict(asset=key,revision=item["revision"],source=source,place=place,
                        holder="",support=label,surface=surface,side=side,pinned=exact,
                        slot=[round(x,7),round(y,7)],turn=turn,angle=angle+turn,
                        xyz=[round(tx+u,7),round(ty+v,7),round(tz+cz,7)],
                        local=[round(cx+x,7),round(cy+y,7),round(cz,7)])
    occupied = f" Other objects: {', '.join(taken)}." if taken else ""
    raise ValueError(f"{name} ({key}) cannot fit at {point} {side} in {place}.{occupied} "
                     f"Change Place {name} or choose a smaller asset.")


def held(name, key, source, place, actor, physical, people, hand=None):
    if actor not in people:
        raise ValueError(f"Unknown holder {actor} for {name}")
    busy = {pose["hand"] for other,pose in physical.items() if other!=name and pose.get("holder")==actor}
    if not hand:
        preference = "RL" if list(people).index(actor)%2 == 0 else "LR"
        hand = next((side for side in preference if side not in busy),None)
    if not hand or hand in busy:
        raise ValueError(f"{actor} has no available hand for {name}. Put another prop down first.")
    return dict(asset=key,revision=catalog().get(key)["revision"],source=source,place=place,
                holder=actor,hand=hand)
