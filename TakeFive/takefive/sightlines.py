"""Fit one continuous travelling camera to a furnished room before baking it in Blender."""
from math import cos, sin, hypot, radians

from .choreography import blocked, PASSAGE


def grip_side(theta,person,item):
    """Film from the open end of the fixture on the side of the actual extended arm."""
    dx,dy=item[0]-person[0],item[1]-person[1]
    return -1 if dx*cos(theta)+dy*sin(theta)<0 else 1


def silhouette(spec,pose):
    """Extrude the actual tabletop footprint. A rectangular bound overstates a cylinder's corners."""
    w,d,h=spec["model"]["size"]
    if spec["form"] in ("can","cylinder","bottle","cup"):
        outline=[(w*.5*cos(radians(a)),d*.5*sin(radians(a))) for a in range(0,360,15)]
    else:
        outline=[(i*w*.5,j*d*.5) for i in (-1,1) for j in (-1,1)]
    x,y,z=pose["xyz"]
    c,s=cos(pose["yaw"]),sin(pose["yaw"])
    return [(x+i*c-j*s,y+i*s+j*c,z+k) for i,j in outline for k in (0.,h)]


def projected_gap(first,second,target,distance,axis,lens):
    """Signed clearance between projected convex silhouettes, as a fraction of picture height."""
    dx,dy,dz=axis
    length=hypot(dx,dy)
    c,s=dx/length,dy/length
    pitch=dz/hypot(length,dz)
    level=length/hypot(length,dz)
    def project(corners):
        result=[]
        for px,py,pz in corners:
            x,y,z=px-target[0],py-target[1],pz-target[2]
            along=c*x+s*y
            depth=distance-along*level-z*pitch
            if depth<=.01:
                return []
            scale=lens/(36*depth)
            result.append(((c*y-s*x)*scale,(z*level-along*pitch)*scale))
        return result
    left,right=project(first),project(second)
    if not left or not right:
        return -1.
    # The normal of every projected edge is a potential separating axis.
    # Five-degree steps conservatively underestimate free space between them.
    best=-1.
    for angle in range(0,360,5):
        u,v=cos(radians(angle)),sin(radians(angle))
        best=max(best,min(u*x+v*y for x,y in left)-max(u*x+v*y for x,y in right))
    return best


def contact_angle(world,clip,state,target,distance,lens,axis,side):
    """Give a stationary contact surface clear space next to other goods, without moving them."""
    obj=clip["target"]
    items=state["items"]
    if obj not in items or items[obj]["holder"]!=clip["at"]:
        return axis
    def shape(key):
        return silhouette(world["objects"][key],items[key])
    nearby=[shape(n) for n,p in items.items() if n not in (obj,clip["item"]) and
            p["holder"]==clip["at"] and hypot(*(a-b for a,b in zip(p["xyz"],items[obj]["xyz"])))<.48]
    if not nearby:
        return axis
    receiver=shape(obj)
    def gap(view):
        return min(projected_gap(p,receiver,target,distance,view,lens) for p in nearby)
    if gap(axis)>=.010:
        return axis
    theta=world["room"]["fixtures"][clip["at"]]["yaw"]
    def offset(front,up):
        return (side*cos(theta)+front*sin(theta),side*sin(theta)-front*cos(theta),up)
    return max([axis,offset(1.35,1.50),offset(.75,1.23),offset(-.82,1.03)],key=gap)


def hand_pan(lens,distance,depth,lateral):
    """Aim a vertical medium single to include a held object without losing the face."""
    if depth<=0:
        return 0.
    # 36 mm sensor in portrait fit. Keep the centre of the object inside the
    # middle 64 percent of the frame and limit the speaker's shift to 22 percent.
    half=10.125/lens
    slope=abs(lateral)/depth
    edge=.64*half
    pan=max(0.,min(.44*half,(slope-edge)/(1.+slope*edge)))
    return (-1 if lateral<0 else 1)*distance*pan


def furniture(room):
    for key,f in room["fixtures"].items():
        if f["form"] in ("open","portal","window"):
            continue
        high=f["size"][2]
        if high>1.02:
            yield key,high,(*f["xy"],f["local_width"]/2+.052,f["local_depth"]/2+.052,f["yaw"])


def obstruction(eye,focus,boxes):
    """Clip an eye-to-subject segment at each shelf height and oriented footprint."""
    for name,top,rect in boxes:
        if min(eye[2],focus[2])>top+.04:
            continue
        a,b=eye,focus
        if max(eye[2],focus[2])>top+.04:
            fraction=(top+.04-eye[2])/(focus[2]-eye[2])
            hit=tuple(v+fraction*(u-v) for v,u in zip(eye,focus))
            if eye[2]>top+.04:
                a=hit
            else:
                b=hit
        if blocked(a,b,rect):
            return name


def choose(room,marks,offset,lens,locked=False):
    """One angle and focal length for the whole move. Keep the subject scale when dollying in."""
    boxes=list(furniture(room))
    dx,dy,dz=offset
    choices=[]
    for factor in (1.,.94,.86,.78,.71,.64,.57,.50):
        if not locked and round(lens*factor)<18:
            continue
        for azimuth in (0,9,-9,17,-17,28,-28,44,-44,62,-62):
            for lift in (0.,.27,.54):
                choices.append(((1-factor)*45+abs(azimuth)*.72+lift*37,azimuth,factor,lift))
    conflict=None
    for _,azimuth,factor,lift in sorted(choices):
        angle=radians(azimuth)
        move=(factor*(dx*cos(angle)-dy*sin(angle)),factor*(dx*sin(angle)+dy*cos(angle)),factor*dz+lift)
        for target,points in marks:
            eye=tuple(v+delta for v,delta in zip(target,move))
            issue=next((name for point in points if (name:=obstruction(eye,point,boxes))),None)
            if issue:
                conflict=conflict or issue
                break
        else:
            if not conflict:
                return {}
            return dict(track_offset=[round(v,6) for v in move],lens=lens if locked else round(lens*factor),
                        clearance=dict(obstacle=conflict,original_lens=lens,turn=azimuth,scale=factor,lift=lift))
    raise ValueError(f"No clear travelling camera past {conflict}. Move the fixture or change the walk.")


def track_offset(cam,t,contact):
    """The same offset is used for clearance checks and each Blender camera key."""
    from .acting import ease
    x,y,z=cam["track_offset"]
    arc=cam.get("track_arc",0.)
    if not arc:
        return x,y,z
    angle=radians(arc)*(1.-ease(t,.24,contact+.14))
    return x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),z


def follow_hand(room,marks,grips,theta,contact,lens,locked):
    """Keep the object clear of the torso and ease back toward the opening at a doorway."""
    fixtures=list(furniture(room))
    side=1 if grips[-1][0]=="R" else -1
    # The view through a real door narrows as the actor steps outside. A bend
    # before it can need more parallax at the beginning than at the threshold.
    for scale in (1.,.94,.86,.78,.71,.64):
        if not locked and round(lens*scale)<18:
            continue
        angle=theta+side*radians(14)
        offset=[round(v*scale,6) for v in (3.05*sin(angle),-3.05*cos(angle),.43)]
        for arc in (0,12,20,26,32,38,46):
            cam=dict(track_offset=offset,track_arc=arc*side,lens=lens if locked else round(lens*scale))
            for i,((target,points),(_,prop)) in enumerate(zip(marks,grips,strict=True)):
                dx,dy,dz=track_offset(cam,i/(len(marks)-1),contact)
                x,y,z=target
                # Signed lateral distance between the actor's centre and the
                # carried object, in the plane perpendicular to the lens.
                gap=side*((prop[1]-y)*dx-(prop[0]-x)*dy)/hypot(dx,dy)
                if gap<(.225 if i in (0,len(marks)-1) else .19):
                    break
                eye=(x+dx,y+dy,z+dz)
                if any(obstruction(eye,point,fixtures) for point in (*points,prop)):
                    break
            else:
                return cam


def fit(world,shot,locked=False):
    from .acting import sample
    c,cam=shot["physical"],shot["camera"]
    if cam["move"]!="track" or c["metres"]<=.01:
        return
    room=world["room"]
    passage=c["op"] in PASSAGE
    if passage:
        theta=room["fixtures"][c["at"]]["yaw"]
        dx,dy=sin(theta)-.31*cos(theta),-cos(theta)-.31*sin(theta)
        mult=3.05/hypot(dx,dy)
        offset=(mult*dx,mult*dy,.43)
    else:
        a,b=c["path"][0],c["path"][-1]
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        if length<.001:
            return
        across=(-1 if dy>0 else 1)*2.56
        offset=((dy*across+dx*.59)/length,(-dx*across+dy*.59)/length,.68)
    marks=[]
    grips=[]
    for frame in range(shot["frames"]):
        state=sample(world,c,frame/(shot["frames"]-1))
        x,y=state["people"][c["actor"]]["xy"]
        if c["op"]=="exit":
            for side,grip in state["people"][c["actor"]]["hands"].items():
                item=grip["prop"]
                if item in shot["props"] and item in state["items"]:
                    grips.append((side,state["items"][item]["xyz"]))
                    break
        points=[(x,y,1.58),(x,y,1.28)]
        px,py=x,y
        for item in shot["props"]:
            if item not in state["items"] or world["objects"][item]["use"]=="carried":
                continue
            u,v,z=state["items"][item]["xyz"]
            if not passage and item==c["item"]:
                px,py=x+.32*(u-x),y+.32*(v-y)
            if z>1.04:
                points.append((u,v,z+.07))
        marks.append(((px,py,1.04 if passage else 1.14),points))
    if len(grips)==len(marks) and len(grips)>1:
        position=follow_hand(room,marks,grips,theta,c["contact"],cam["lens"],locked)
        if position:
            cam.update(position)
            return
    cam.update(choose(room,marks,offset,cam["lens"],locked))
