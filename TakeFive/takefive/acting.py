"""Sample all performers in one continuous world before putting a lens on the action."""
from math import atan2, sin, cos, pi, dist
from .choreography import DISPLAYS, SURFACES, along, local, stride

TAU = 2*pi


def ease(t,a=0.,b=1.):
    x = min(1.,max(0.,(t-a)/(b-a)))
    return x*x*(3-2*x)


def mix(a,b,p):
    return [x+(y-x)*p for x,y in zip(a,b)]


def turn(a,b,p):
    return a+p*atan2(sin(b-a),cos(b-a))


def offset(xy,yaw,x,y,z):
    return [xy[0]+x*cos(yaw)-y*sin(yaw),xy[1]+x*sin(yaw)+y*cos(yaw),z]


def eyeline(people,name,shots,index,phase):
    """The partner sets attention throughout a conversation, across every camera cut."""
    if len(people)!=2:
        return 0.
    def speaking(i):
        return 0<=i<len(shots) and shots[i]["physical"]["op"]=="say"
    weight=1. if speaking(index) else 0.
    if not weight:
        if speaking(index-1):
            weight=1.-ease(phase,0.,.21)
        if speaking(index+1):
            weight+=ease(phase,.79,1.)
    if not weight:
        return 0.
    actor=people[name]
    partner=next(p for k,p in people.items() if k!=name)
    dx,dy=(a-b for a,b in zip(partner["xy"],actor["xy"]))
    if dx*dx+dy*dy<.04:
        return 0.
    delta=turn(actor["yaw"],atan2(dy,dx),1.)-actor["yaw"]
    # Preserve a deliberate turn away. Head motion alone cannot face someone behind us.
    return delta*weight if abs(delta)<1.1 else 0.


def standing(mark,fixtures):
    if "facing" in mark:
        return mark["facing"]
    f = fixtures[mark["station"]]
    return f["yaw"]+(-pi/2 if mark["side"] in ("behind","outside") else 0 if mark["side"]=="beside" else pi/2)


def body(world,c,name,t):
    marks = world["room"]["fixtures"]
    a = c["before"]["people"][name]
    b = c["after"]["people"][name]
    start,end = standing(a,marks),standing(b,marks)
    walking = c["actor"]==name and c["metres"]>.001
    if not walking:
        return dict(xy=a["xy"],yaw=turn(start,end,ease(t,.62,1.)),gait=0.,distance=0.)
    # Ease just the first and last half stride to keep the foot speed credible.
    stop = .69 if c.get("release") else .96
    start_walk = .095 if c["op"]=="enter" else .067
    at = min(1.,max(0.,(t-start_walk)/(stop-start_walk)))
    p = stride(at)
    xy,_ = along(c["path"],p)
    past = along(c["path"],p-.08)[0]
    next_ = along(c["path"],p+.08)[0]
    heading = atan2(next_[1]-past[1],next_[0]-past[0])
    yaw = turn(start,heading,ease(t,0,.14))
    yaw = turn(yaw,end,ease(t,stop-.12,stop+.045 if stop<.95 else 1))
    gait = ease(at,0,.12)*(1-ease(at,.88,1))
    return dict(xy=xy,yaw=yaw,gait=gait,distance=c["metres"]*p)


def surface(f,obj):
    """Position the base on the working side of a fixture, with instruments clear of the main target."""
    shape = obj["model"]
    h = shape["size"][2]
    if f["form"] in DISPLAYS:
        return local(f,0,-f["local_depth"]/2+min(.105,shape["size"][1]/2+.03),1.085)
    if f["form"]=="portal":
        return local(f,.23,-.08,2.05)
    if f["form"]=="open":
        return local(f)
    top = f["size"][2]
    x,y = -.036,-.075
    if "lid_angle" in shape:
        # Face the front of the fixture. Leave room for the cover behind the base.
        x,y = 0.,.036
    elif obj["use"]=="fixed" or obj["form"] in ("reader","screen"):
        x,y = .148,-.163
    elif obj["form"]=="hand_tool":
        x,y = -.09,.15
    return local(f,x,y,top)


def grip_offset(spec,angle):
    return offset((0,0),angle,*spec["model"]["anchors"]["grip"])


def item_at(world,name,support,people,held=False):
    obj = world["objects"][name]
    if support not in people:
        f = world["room"]["fixtures"][support]
        return surface(f,obj),f["yaw"]+(pi if obj["form"]=="hand_tool" else 0.)
    actor = people[support]
    yaw = actor["yaw"]
    z = 1.20+.018*sin(actor["distance"]*6.05)*actor["gait"]
    angle = yaw-pi/2
    if "lid_angle" in obj["model"]:
        # Cradle the base in the left palm so the right hand can work the catch.
        pos = offset(actor["xy"],yaw,.32,.096,z)
    elif obj["form"]=="hand_tool":
        pos = offset(actor["xy"],yaw,.208,-.305,1.128)
    elif not held and (obj["form"] in ("flat_card","phone","key") or
                       obj["use"]=="carried" and obj["form"] not in ("can","cylinder","bottle")):
        # Personal belongings stay at the hip unless being used.
        pos = offset(actor["xy"],yaw,.022,-.157,.957)
    else:
        pos = offset(actor["xy"],yaw,.298,-.232,z)
    return [a-b for a,b in zip(pos,grip_offset(obj,angle))],angle


def reach(sample,world,name,actor,power,side="R"):
    item = sample["items"][name]
    a = grip_offset(world["objects"][name],item["yaw"])
    xyz = [x+y for x,y in zip(item["xyz"],a)]
    hands = sample["people"][actor]["hands"]
    if side not in hands or hands[side]["weight"]<power:
        hands[side] = dict(point=xyz,weight=power,prop=name)


def lid_motion(c):
    """Cue on unlatching to open, or on latching at the end of the close."""
    hit=c["contact"]
    return (hit,hit+.62*(1-hit)) if c["op"]=="open" else (.32*hit,hit)


def leading_edge(model,pose):
    pivot=model["anchors"]["hinge"]
    x,y,z=(a-b for a,b in zip(model["anchors"]["pull"],pivot))
    angle=pose["lid"]
    xyz=pose["xyz"]
    return offset(xyz,pose["yaw"],pivot[0]+x,pivot[1]+y*cos(angle)-z*sin(angle),
                  xyz[2]+pivot[2]+y*sin(angle)+z*cos(angle))


def gaze_at_prop(clip,objects):
    for beat in [*clip.get("also",()),clip]:
        if beat["op"]=="look" and beat["actor"]==clip["actor"]:
            for field in ("target","item"):
                if beat.get(field) in objects:
                    return beat[field]


def reach_start(contact):
    """Fraction of the action when a receiving hand starts to extend."""
    return max(0.,contact-.34)


def sample(world,c,t):
    """Return the state of every moving element at a fractional instant in an interval."""
    fixtures = world["room"]["fixtures"]
    people = {name:dict(body(world,c,name,t),hands={}) for name in c["before"]["people"]}
    actor = c["actor"]
    op,subject,receiver = c["op"],c["item"],c["target"]
    out = dict(people=people,items={},doors={},contact=c["contact"])
    hit = c["contact"]
    active = people[actor]
    for name,prop in world["objects"].items():
        old,new = c["before"]["holders"][name],c["after"]["holders"][name]
        held=name in c.get("in_hand",())
        start,angle = item_at(world,name,old,people,held)
        finish,end = item_at(world,name,new,people,held)
        old_holder,new_holder = old in people,new in people
        change = old!=new
        progress = ease(t,hit,hit+.35) if new_holder else ease(t,hit-.215,hit)
        if old_holder and new_holder and change:
            span=min(.25,hit,1.-hit)
            progress = ease(t,hit-span,hit+span)
        xyz = mix(start,finish,progress)
        if change:
            xyz[2] += .07*sin(pi*progress)
        elif subject==name and c.get("regrip"):
            xyz[2] += .082*ease(t,0.,hit)*(1-ease(t,hit,.96))
        out["items"][name] = dict(xyz=xyz,yaw=turn(angle,end,progress),
                                   holder=new if t>=hit else old,signal=False)
        if "lid_angle" in prop["model"]:
            state=c["before"]["opened"][name]
            if name==subject and op in ("open","close"):
                phase=ease(t,*lid_motion(c))
                state=phase if op=="open" else 1-phase
            out["items"][name]["lid"]=prop["model"]["lid_angle"]*state
    for cue in c.get("ready",[]):
        # Draw a personal item before the insert, put it away after it, all on the same clock.
        item = out["items"][cue["item"]]
        target = out["items"][cue["target"]]
        axis = people[cue["actor"]]["yaw"]
        z = target["xyz"][2]+world["objects"][cue["target"]]["model"]["size"][2]
        near = offset(target["xyz"],axis,-.154,.088,z+.165)
        weight = ease(t,.62,.97) if cue["phase"]=="draw" else 1-ease(t,0,.23) if cue["phase"]=="stow" else 1.
        item["xyz"] = mix(item["xyz"],near,weight)
        item["yaw"] = turn(item["yaw"],axis-.32,weight)
        if cue["phase"]!="use":
            reach(out,world,cue["item"],cue["actor"],weight)
    for name,value in out["items"].items():
        prop = world["objects"][name]
        old,new = c["before"]["holders"][name],c["after"]["holders"][name]
        if "lid" in value and old==new:
            if old in people:
                reach(out,world,name,old,1.,"L")
            if name==subject and op in ("open","close"):
                a,b=lid_motion(c)
                power=ease(t,.04*a,a)*(1-ease(t,b,b+.94*(1-b)))
                if power:
                    active["hands"]["R"]=dict(point=leading_edge(prop["model"],value),weight=power,prop=name)
            continue
        if name==subject and op in ("aim","touch","press") and receiver in out["items"]:
            target = out["items"][receiver]
            center = target["xyz"]
            model = world["objects"][receiver]["model"]
            point = offset(center,target["yaw"],*model["anchors"]["target"])
            point[2] += center[2]
            approach = ease(t,.085,hit-.03)*(1-ease(t,hit+.13,.94))
            if op=="aim":
                # The emitter faces local +Y. The object being read stays still.
                point = offset(center,active["yaw"],-.20,0,model["size"][2]*.59)
                point[2] = max(center[2]+.033,point[2]-prop["model"]["size"][2]*.61)
            elif op=="touch":
                point[2] += .008
            if op=="press":
                # Reach over the target first, then drive the base straight down.
                # A contactless tap deliberately retains a small gap.
                above = [point[0],point[1],point[2]+.116]
                lift = ease(t,hit*.1,hit*.72)*(1-ease(t,hit+.50*(1-hit),.99))
                down = ease(t,hit*.72,hit)*(1-ease(t,hit+.13*(1-hit),hit+.50*(1-hit)))
                value["xyz"] = mix(mix(value["xyz"],above,lift),point,down)
            else:
                value["xyz"] = mix(value["xyz"],point,approach)
                value["xyz"][2] += .118*sin(pi*approach)
            value["signal"] = hit-.045<=t<=hit+.14
            target["signal"] = hit<=t<=hit+.32
            reach(out,world,name,actor,1. if old==actor and (prop["form"]=="hand_tool" or op=="touch")
                  else ease(t,0,.19)*(1-ease(t,.84,1.)))
            continue
        if old!=new:
            hand="L" if "lid" in value else "R"
            if old in people:
                reach(out,world,name,old,1-ease(t,hit+.015,min(1.,hit+.17)),hand)
            if new in people:
                reach(out,world,name,new,ease(t,reach_start(hit),hit-.03),hand)
        elif old in people and (name in c.get("in_hand",()) or prop["form"]=="hand_tool" or
                (prop["form"] not in ("flat_card","phone","key") and prop["use"]!="carried")):
            reach(out,world,name,old,1.)
    focus=gaze_at_prop(c,out["items"])
    if focus:
        point=out["items"][focus]["xyz"]
        dx,dy=(x-y for x,y in zip(point,active["xy"]))
        height=point[2]+world["objects"][focus]["model"]["size"][2]*.65
        yaw=turn(active["yaw"],atan2(dy,dx),1.)-active["yaw"]
        pitch=atan2(1.61-height,max(.05,dist(point[:2],active["xy"])))
        # A look carried under a line returns to the listener before the main delivery.
        end=.34 if op=="say" else 1.
        if abs(yaw)<1.42:
            weight=ease(t,.02*end,.37*end)*(1-ease(t,.69*end,end))
            active["glance"]=(max(-.86,min(.86,yaw)),max(-.3,min(.55,pitch)),weight)
    if op in ("enter","exit"):
        f = fixtures[c["at"]]
        direction = -1 if op=="enter" else 1
        span = .22 if op=="enter" else 1-hit
        phase = ease(t,hit,hit+span*.52)
        if op=="enter":
            phase *= 1-ease(t,hit+.27,hit+.48)
        angle = phase*direction*1.53
        out["doors"][c["at"]] = angle
        if hit-.10<=t<=hit+.17:
            pivot = local(f,-.557,0.)
            grip = .876 if op=="enter" else .43
            knob = offset(pivot,f["yaw"]+angle,grip,-direction*.061,1.16)
            shoulder = offset(active["xy"],active["yaw"],0,.235,1.43)
            gap = dist(shoulder,knob)
            # The leaf keeps swinging on its hinges after the pushing hand releases.
            power = ease(t,max(0.,hit-.10),hit)*(1-ease(t,hit+.02,hit+.10))*(1-ease(gap,.63,.72))
            if power>.001:
                active["hands"]["L"] = dict(point=knob,weight=power,prop=c["at"])
    return out


def prepare_contacts(world,shots):
    # An explicit handoff or pickup keeps even a small personal object in the hand
    # across cuts. Items used only for a tap can stay at the hip until drawn.
    held={s["physical"]["item"] for s in shots if s["physical"]["op"] in ("give","take","place","carry")}
    held=sorted(n for n in held if n in world["objects"] and (
                world["objects"][n]["form"] in ("key","phone","flat_card") or world["objects"][n]["use"]=="carried"))
    for shot in shots:
        c=shot["physical"]
        c["ready"] = []
        c.pop("in_hand",None)
        c.pop("regrip",None)
        if held:
            c["in_hand"]=held
        if c["op"]=="take" and c["before"]["holders"].get(c["item"])==c["actor"]:
            c["regrip"]=True
    for i,shot in enumerate(shots):
        c = shot["physical"]
        if (c["op"]=="touch" and c["before"]["holders"].get(c["item"])==c["actor"]
                and c["target"] in world["objects"]):
            for j,phase in ((i-1,"draw"),(i,"use"),(i+1,"stow")):
                if 0<=j<len(shots):
                    shots[j]["physical"]["ready"].append(dict(item=c["item"],target=c["target"],actor=c["actor"],phase=phase))


def check_contacts(world,shots):
    """Contact evidence is derived from the stage mechanics before either camera or photo selection."""
    evidence = []
    previous = None
    for shot in shots:
        c = shot["physical"]
        if previous:
            for group,key in (("items","xyz"),("people","xy")):
                now = sample(world,c,0.)[group]
                for name,value in now.items():
                    gap = dist(previous[group][name][key],value[key])
                    if gap>.012:
                        raise ValueError(f'{shot["id"]} breaks {name} continuity by {gap:.3f} m')
                    if abs(previous[group][name].get("lid",0.)-value.get("lid",0.))>.001:
                        raise ValueError(f'{shot["id"]} breaks {name} lid continuity')
        at = sample(world,c,c["contact"])
        hands = at["people"][c["actor"]]["hands"]
        if c.get("door_hand"):
            push=hands.get(c["door_hand"],{})
            if push.get("prop")!=c["at"] or push.get("weight",0.)<.95:
                raise ValueError(f'{shot["id"]} cannot reach {c["at"]} at the door cue')
        row = dict(id=c["id"],shot=shot["id"],operation=c["op"],actor=c["actor"],
                   frame=shot["start"]+round((shot["frames"]-1)*c["contact"]),hands=hands)
        if c["op"] in ("open","close"):
            name=c["item"]
            a,b=lid_motion(c)
            points=[]
            for i in range(9):
                pose=sample(world,c,a+(b-a)*i/8)
                actor=pose["people"][c["actor"]]
                hand=actor["hands"].get("R",{})
                shoulder=offset(actor["xy"],actor["yaw"],0,-.235,1.43)
                edge=leading_edge(world["objects"][name]["model"],pose["items"][name])
                if (hand.get("prop")!=name or hand["weight"]<.99 or dist(hand["point"],edge)>.001
                        or dist(shoulder,edge)>.79):
                    raise ValueError(f'{shot["id"]} cannot reach the moving lid of {name}')
                points.append(edge)
            row.update(target=name,opened=c["after"]["opened"][name],
                       travel_m=round(sum(dist(x,y) for x,y in zip(points,points[1:])),4))
        participants=[c["actor"]]
        if c["op"]=="give":
            participants.append(c["target"])
            row.update(recipient=c["target"],receiving_hands=at["people"][c["target"]]["hands"])
        for participant in participants:
            actor = at["people"][participant]
            if c["op"]=="give" and not any(h["prop"]==c["item"] and h["weight"]>.99
                                             for h in actor["hands"].values()):
                raise ValueError(f'{shot["id"]} {participant} has no grip on {c["item"]} at handoff')
            for side,hand in actor["hands"].items():
                shoulder = offset(actor["xy"],actor["yaw"],0,.235 if side=="L" else -.235,1.43)
                gap = dist(shoulder,hand["point"])
                if gap>.79 and hand["prop"] in world["objects"] and hand["weight"]>.8:
                    raise ValueError(f'{shot["id"]} {participant} cannot reach {hand["prop"]} at {gap:.2f} m')
        if c["op"] in ("aim","touch","press") and c["target"] in at["items"]:
            item,target = (at["items"][c[k]] for k in ("item","target"))
            row.update(target=c["target"],tool=c["item"],tool_xyz=item["xyz"],target_xyz=target["xyz"])
            if c["op"] in ("touch","press"):
                target_anchor = world["objects"][c["target"]]["model"]["anchors"]["target"]
                point = offset(target["xyz"],target["yaw"],*target_anchor)
                point[2] += target["xyz"][2]
                row["clearance_m"] = round(dist(item["xyz"],point),4)
                if row["clearance_m"]>(.001 if c["op"]=="press" else .035):
                    raise ValueError(f'{shot["id"]} contact misses the declared target')
        evidence.append(row)
        previous = sample(world,c,1.)
    return evidence
