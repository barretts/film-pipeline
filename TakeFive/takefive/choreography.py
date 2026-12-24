"""A performance in room coordinates. Editing a lens never changes a mark or possession."""
from copy import deepcopy
from heapq import heappop, heappush
from math import atan2, cos, dist, hypot, isfinite, pi, sin

SURFACES = ("counter","desk","worktop","table")
DISPLAYS = ("shelf","display","cabinet")
PASSAGE = ("enter","exit")
HAND_WORK = ("take","aim","place","give","touch","press","open","close")
RADIUS = .255


def rounded(point):
    return [round(v,5) for v in point]


def local(fixture,x=0.,y=0.,z=0.):
    a = fixture["yaw"]
    return rounded((fixture["xy"][0]+x*cos(a)-y*sin(a),fixture["xy"][1]+x*sin(a)+y*cos(a),z))


def design_floor(spec,existing=None):
    """Solve reserved wall stretches before free-standing furniture. All yaw angles are in radians."""
    if existing:
        room = deepcopy(existing)
        wide,deep = room["width"],room["depth"]
    else:
        wide,deep = {"compact":(5.45,4.9),"medium":(6.7,5.7),"large":(8.8,7.25)}[spec["size"]]
        room = dict(width=wide,depth=deep,height=2.88,fixtures={},walls=spec["walls"])
    fixtures = room["fixtures"]
    def overlap(a,b):
        return all(abs(a["xy"][k]-b["xy"][k])<(a["size"][k]+b["size"][k])*.5+.48 for k in (0,1))
    def placed(label,f,options):
        for x,y,yaw,w,d,h,wall in options:
            xspan,yspan = (d,w) if abs(sin(yaw))>.5 else (w,d)
            item = dict(f,xy=rounded((x,y)),yaw=yaw,size=[xspan,yspan,h],wall=wall,local_width=w,local_depth=d)
            if (abs(x)+xspan/2>wide/2+.08 or abs(y)+yspan/2>deep/2+.08
                    or f["form"]!="open" and any(overlap(item,r) for r in fixtures.values() if r["form"]!="open")):
                continue
            fixtures[label] = item
            return
        raise ValueError(f"No accessible footprint left for {label} in this room")
    for name,f in sorted(spec["fixtures"].items(),key=lambda row:row[1]["form"]!="portal"):
        if name in fixtures:
            continue
        form,area = f["form"],f["area"]
        side = -1 if "left" in area else 1 if "right" in area else 0
        depth = -1 if "near" in area else 1 if "far" in area or area=="back" else 0
        if form in ("portal","window",*DISPLAYS):
            w,d,h = (1.22,.07,2.23) if form=="portal" else (1.34,.39,2.11) if form in DISPLAYS else (1.66,.07,2.2)
            wall = "left" if side==-1 else "right" if side==1 else "back"
            options = []
            for panel in dict.fromkeys((wall,"back","left","right")):
                positions = (side*wide*.28,0,-wide*.28,wide*.28) if panel=="back" else (depth*deep*.25,0,deep*.25,-deep*.25)
                for at in positions:
                    if panel=="back":
                        options.append((at,deep/2-d/2,0,w,d,h,panel))
                    else:
                        sign = 1 if panel=="right" else -1
                        options.append((sign*(wide/2-d/2),at,-sign*pi/2,w,d,h,panel))
        else:
            w,d,h = (1.72,.61,1.035) if form in SURFACES else (.52,.52,.48) if form=="seat" else (.1,.1,.01)
            options = [(x,y,0,w,d,h,"floor") for x in dict.fromkeys((side*wide*.218,0,-wide*.21,wide*.21))
                       for y in dict.fromkeys((depth*deep*.098,0,deep*.18,-deep*.18))]
        placed(name,f,options)
    return room


def mark(f,side):
    """Local front is -Y. Each interaction point is measured from the support."""
    if f["form"]=="portal":
        y = .57 if side=="outside" else -.70
        return local(f,0,y)[:2]
    if f["form"] in DISPLAYS:
        return local(f,-.22,-f["local_depth"]/2-.425)[:2]
    if f["form"]=="seat":
        return local(f)[:2]
    if side=="beside":
        return local(f,-f["local_width"]/2-.35,0)[:2]
    sign = 1 if side=="behind" else -1
    return local(f,sign*.215,sign*(.595 if f["form"] in SURFACES else .72))[:2]


def rectangles(room):
    for row in room["fixtures"].values():
        if row["form"] in ("open","window","portal","seat"):
            continue
        x,y = row["xy"]
        w,h = [dim/2+RADIUS for dim in (row["local_width"],row["local_depth"])]
        yield (x,y,w,h,row["yaw"])


def blocked(a,b,rect):
    """Clip in the furniture's local coordinates. A diagonal counter leaves two walkable corners."""
    if len(rect)==5:
        x,y,w,h,angle = rect
        co,si = cos(angle),sin(angle)
        def transform(p):
            return ((p[0]-x)*co+(p[1]-y)*si,(p[1]-y)*co-(p[0]-x)*si)
        a,b,rect = transform(a),transform(b),(-w,-h,w,h)
    low,high = 0.,1.
    for axis in (0,1):
        d = b[axis]-a[axis]
        if abs(d)<1.e-8:
            if not rect[axis]<=a[axis]<=rect[axis+2]:
                return False
            continue
        p,q = (rect[axis]-a[axis])/d,(rect[axis+2]-a[axis])/d
        low,high = max(low,min(p,q)),min(high,max(p,q))
        if high<low:
            return False
    return True


def route(room,start,end):
    if dist(start,end)<.001:
        return [start]
    obstacles = list(rectangles(room))
    nodes = [start,end]
    for x,y,w,h,yaw in obstacles:
        co,si = cos(yaw),sin(yaw)
        for u in -w-.055,w+.055:
            for v in -h-.055,h+.055:
                i,j = x+co*u-si*v,y+si*u+co*v
                if (abs(i)<room["width"]/2-.25 and abs(j)<room["depth"]/2-.25 and
                        not any(blocked((i,j),(i,j),box) for box in obstacles)):
                    nodes.append(rounded((i,j)))
    pending = [(0.,0,[0])]
    done = set()
    while pending:
        length,i,path = heappop(pending)
        if i==1:
            return [nodes[k] for k in path]
        if i in done:
            continue
        done.add(i)
        for j,goal in enumerate(nodes):
            if j in done or any(blocked(nodes[i],goal,box) for box in obstacles):
                continue
            heappush(pending,(length+dist(nodes[i],goal),j,path+[j]))
    raise ValueError(f"No safe walking path between {start} and {end}. Check furniture clearance.")


def length(path):
    return sum(dist(a,b) for a,b in zip(path,path[1:]))


def stride(at):
    """Fraction of a walk covered after easing the first and last half-strides."""
    if at<.09:
        return (at*at/.18)/.91
    if at>.91:
        return 1.-((1-at)**2/.18)/.91
    return (at-.045)/.91


def exit_contact(path):
    """Push with the free hand half a metre inside the door on the last straight approach."""
    total=length(path)
    # The last leg goes from the indoor mark to the pavement across the threshold.
    # Seek the same eased distance used by the walk, including the head and tail holds.
    goal=1.-(length(path[-2:])-.20)/total
    lo,hi=0.,1.
    for _ in range(24):
        middle=(lo+hi)*.5
        if stride(middle)<goal:
            lo=middle
        else:
            hi=middle
    return .067+(.96-.067)*(lo+hi)*.5


def along(path,t):
    remaining = max(0.,min(1.,t))*length(path)
    for a,b in zip(path,path[1:]):
        d = dist(a,b)
        if remaining<d:
            return [x+(y-x)*(remaining/d) for x,y in zip(a,b)],atan2(b[1]-a[1],b[0]-a[0])
        remaining -= d
    return path[-1],atan2(path[-1][1]-path[-2][1],path[-1][0]-path[-2][0]) if len(path)>1 else 0.


def prepare(events):
    """Give short reactions their own moments, sharing a camera interval with the line or walk."""
    clips = []
    pending = []
    for i,current in enumerate(events):
        event = deepcopy(current)
        following = events[i+1] if i+1<len(events) else None
        prev = clips[-1] if clips else None
        op = event["op"]
        if op in ("look","react","gesture") and following and following["op"]=="say" and following["actor"]==event["actor"]:
            pending.append(event)
            continue
        if op=="sound" and prev:
            prev["also"].append(event)
            continue
        if op=="place" and prev and prev["op"] in ("walk","carry") and prev["actor"]==event["actor"] and prev["at"]==event["at"]:
            prev.update(release=True,item=event["item"],action=prev["action"]+". "+event["action"])
            prev["also"].append(event)
            continue
        if op in ("carry","walk") and event["item"].lower()!="none":
            next_use = next((r for r in events[i+1:] if event["item"] in (r["item"],r["target"])),None)
            if next_use and (next_use["op"]=="take" or next_use["actor"]!=event["actor"] and
                             next_use["op"] in ("touch","aim","press")):
                event["release"] = True
        clips.append(dict(event,also=pending))
        pending = []
    return clips


def block(spec,events,room=None):
    """Persist all actors and props even during closeups. Allocate elapsed time to every change of station."""
    room = room or design_floor(spec)
    places = room["fixtures"]
    people = deepcopy(spec["initial"])
    clips = prepare(events)
    for name,p in people.items():
        first = next((e for e in clips if e["actor"]==name),None)
        if first and first["op"]=="enter":
            p.update(station=first["at"],side="outside")
        p["xy"] = mark(places[p["station"]],p["side"])
    # Two participants at an opposed work surface need separate marks even if only one speaks.
    for n,p in people.items():
        for other in people:
            if other!=n and dist(p["xy"],people[other]["xy"])<.45:
                p["side"] = "behind" if people[other]["side"]!="behind" else "front"
                p["xy"] = mark(places[p["station"]],p["side"])
    possessions = {k:v["start"] for k,v in spec["objects"].items()}
    opened = {}
    for name,obj in spec["objects"].items():
        if "lid_angle" in obj.get("model",{}):
            first = next((e["op"] for e in clips if e["item"]==name and e["op"] in ("open","close")),None)
            opened[name] = obj.get("opened",first=="close")
    for i,e in enumerate(clips):
        actor,op,at = e["actor"],e["op"],e["at"]
        p = people[actor]
        e["before"] = dict(people=deepcopy(people),holders=dict(possessions))
        if opened:
            e["before"]["opened"]=dict(opened)
        path = [p["xy"]]
        # Stationary beats preserve marks, including during reverse shots.
        if op in (*PASSAGE,"walk","carry","sit","rise",*HAND_WORK):
            if at not in places:
                at = p["station"]
                e["at"] = at
            if op=="exit":
                path = route(room,p["xy"],mark(places[at],"front"))
                path.append(mark(places[at],"outside"))
                # The same exterior mark starts an entrance and ends a departure.
                # Stay facing along the exit path instead of turning back to the room.
                a,b = path[-2:]
                p.update(station=at,side="outside",facing=atan2(b[1]-a[1],b[0]-a[0]))
            elif op=="enter":
                p.pop("facing",None)
                path.append(mark(places[at],"front"))
                p.update(station=at,side="front")
                after = clips[i+1] if i+1<len(clips) else None
                if after and after["op"]=="take" and after["actor"]==actor and after["at"] in places:
                    dest = mark(places[after["at"]],"front")
                    path.extend(route(room,path[-1],dest)[1:])
                    p["station"] = after["at"]
            elif p["station"]!=at or p["side"]=="outside":
                p.pop("facing",None)
                side = "front"
                occupied = any(r["station"]==at and r["side"]=="front" for k,r in people.items() if k!=actor)
                if occupied and places[at]["form"] in SURFACES:
                    side = "behind"
                path = route(room,p["xy"],mark(places[at],side))
                p.update(station=at,side=side)
            p["xy"] = path[-1]
        item = e["item"]
        if op in ("open","close"):
            if item not in opened:
                raise ValueError(f"{e['id']} needs a hinge on {item}")
            if possessions[item] not in (actor,at):
                raise ValueError(f"{e['id']} cannot reach {item} at {at}. Last at {possessions[item]}.")
            if opened[item]==(op=="open"):
                raise ValueError(f"{e['id']} {item} is already {op if op=='open' else 'closed'}")
            opened[item] = op=="open"
        elif op=="take":
            if item not in possessions:
                raise ValueError(f"{e['id']} needs the missing {item}")
            if possessions[item] not in (actor,at):
                raise ValueError(f"{e['id']} cannot pick up {item} at {at}. Last at {possessions[item]}.")
            possessions[item] = actor
        elif op=="give":
            if possessions.get(item)!=actor or e["target"] not in people or e["target"]==actor:
                raise ValueError(f"{e['id']} needs {actor} holding {item} and a different recipient")
            possessions[item] = e["target"]
        elif op=="place" or e.get("release"):
            if possessions.get(item)!=actor:
                raise ValueError(f"{e['id']} requires {actor} to hold {item} first")
            possessions[item] = at
        e["after"] = dict(people=deepcopy(people),holders=dict(possessions))
        if opened:
            e["after"]["opened"]=dict(opened)
        e["path"] = path
        e["metres"] = round(length(path),3)
        if op in ("aim","touch","press","open","close") and e["cue"]=="none":
            for key in (item,e["target"]):
                sound = spec["objects"].get(key,{}).get("response","none")
                if sound!="none":
                    e["cue"] = sound
                    break
        contact = {"take":.43,"aim":.55,"touch":.53,"press":.5,"place":.63,"give":.55,"open":.42,"close":.55}
        e["contact"] = contact.get(op,.82 if e.get("release") else .18)
        if op=="enter":
            e["contact"] = min(.23,.38/max(1.,e["metres"]))
        if op=="exit":
            e["contact"] = exit_contact(path)
            e["door_hand"] = "L"
        if any(not all(isfinite(x) for x in xy) for xy in path):
            raise ValueError("Nonfinite movement")
        walk = e["metres"]/1.22
        motion = .93 if op in PASSAGE else .95 if e.get("release") else 1.7 if op in HAND_WORK else .4
        e["minimum"] = round(max(1.35,walk+motion),2)
    # Finish turning out from a pickup before cutting to the travelling angle.
    # Both shots share the turn endpoint, so the held object doesn't teleport.
    for take,walk in zip(clips,clips[1:]):
        if (take["op"]=="take" and walk["op"] in ("walk","carry","exit")
                and walk["metres"]>.6 and take["actor"]==walk["actor"] and take["metres"]<.01):
            a,b = walk["path"][:2]
            yaw = atan2(b[1]-a[1],b[0]-a[0])
            target = take["after"]["people"][take["actor"]]
            fixture = places[target["station"]]
            initial = fixture["yaw"]+pi*.5
            delta = atan2(sin(yaw-initial),cos(yaw-initial))
            # One natural pivot within the tail of an insert. Complete larger turns during the walk.
            aim = initial+max(-1.52,min(1.52,delta))
            target["facing"] = walk["before"]["people"][walk["actor"]]["facing"] = aim
    return room,clips
