"""Build a single editable location and measured contact props. Blender process only."""
from math import pi
import bpy
from takefive import stage
from takefive.choreography import DISPLAYS, SURFACES
from takefive.workshop import COLORS
import prop_rig

box,oval,cyl,bar,empty = stage.box,stage.oval,stage.cyl,stage.bar,stage.empty
METAL,INK,LIGHT = "B4C4C9","243644","EEEDE2"


def window(root,x,y,w,h):
    box("Glass",(x,y,1.59),(w,.035,h),"90C7D2",root)
    for i in (-1,0,1):
        box("Mullion",(x+i*w/2,y-.025,1.59),(.041,.052,h+.07),METAL,root)
    for z in (1.59-h/2,1.59+h/2):
        box("Sill",(x,y-.025,z),(w+.084,.06,.04),LIGHT,root)


def wall(label,w,h,xy,yaw,doorways,shade):
    root = empty("Wall • "+label,(*xy,0.))
    root.rotation_euler.z = yaw
    start = -w/2
    panels = []
    for door in sorted(doorways,key=lambda r:r[0]):
        x,size,z = door
        panels.append((start,x-size/2))
        box("Lintel",(x,0,(z+h)/2),(size,.052,h-z),shade,root)
        start=x+size/2
    panels.append((start,w/2))
    for left,right in panels:
        width = right-left
        if width<.02:
            continue
        x = (left+right)/2
        box("Wall finish",(x,0,h/2),(width,.052,h),shade,root)
        box("Skirting",(x,-.03,.054),(width,.018,.108),INK,root)
        box("Cornice",(x,-.024,h-.22),(width,.032,.075),"697E76",root)
    return root


def doorway(root,k,f):
    w,d,h = f["local_width"],f["local_depth"],f["size"][2]
    trim = COLORS[f["color"]]
    for i in (-1,1):
        box(k+" jamb",(i*(w/2-.023),0,h/2),(.053,.15,h),trim,root)
    box("Frame header",(0,0,h-.034),(w,.15,.068),trim,root)
    pivot = empty(k+" • Hinge",(-.557,0,0),root)
    pivot.empty_display_type = "ARROWS"
    for i in (0,1.11):
        box("Swing door stile",(i,0,1.08),(.058,.051,2.13),trim,pivot)
    for z,size in ((.13,.234),(1.03,.05),(2.1,.09)):
        box("Door rail",(.555,0,z),(1.115,.05,size),trim,pivot)
    for sign in (-1,1):
        bar("Handle",(.879,sign*.06,.91),(.879,sign*.06,1.32),.021,INK,pivot)
        for z in (.91,1.32):
            bar("Handle post",(.879,0,z),(.879,sign*.06,z),.011,INK,pivot)
    box("Hanger",(.855,0,2.013),(.014,.014,.155),INK,pivot)
    oval("Brass bell",(.855,0,1.955),(.048,.048,.045),"D5A348",pivot)
    cyl("Bell lip",(.855,0,1.92),.057,.015,"D5A348",pivot)
    box("Threshold",(0,0,.009),(1.21,.156,.018),METAL,root)
    # Exterior is behind the door opening, never parented to the moving leaf.
    box("Daylight",(0,2.5,1.4),(7,.042,4),"A7CED7",root)
    box("Pavement",(0,1.3,-.022),(6,2.62,.04),"9F9991",root)
    return pivot


def stock(root,w,d,shade,h):
    box("Rack back",(0,d*.31,h*.5),(w,.055,h),shade,root)
    for x in (-w/2+.03,w/2-.03):
        box("Rack end",(x,0,h*.5),(.064,d,h),shade,root)
        box("Strip light",(x,-d/2-.01,h*.56),(.027,.03,h*.79),"E6F9FF",root)
    colors = ("AE4347","254C6B","E6AA4D","498967","BF6A38","F2E7DA","304944")
    for row,z in enumerate((.21,.50,.785,1.085,1.397,1.69,1.984)):
        box("Shelf",(0,0,z-.024),(w,d,.048),shade,root)
        box("Shelf lip",(0,-d/2,z-.024),(w,.026,.026),METAL,root)
        if row==6:
            continue
        for j in range(-5,6):
            if row==3 and -1<=j<=1:
                continue
            tint = colors[(row*2+(j+5)//3)%len(colors)]
            x = j*.104
            height = .183 if row%2 else .15
            cyl("Stock",(x,-.075,z+height/2),.038,height,tint,root)
            cyl("Foil",(x,-.075,z+height-.004),.039,.009,METAL,root)
            cyl("Label",(x,-.075,z+height*.53),.039,.033,LIGHT,root)
    box("Fascia",(0,0,2.044),(w,d,.13),shade,root)


def shelving(root,w,d,h,shade,interactive,island):
    """Scale simple stock to the measured shelf. Keep the real grab point clear."""
    levels = [z for z in (.20,.49,.78,1.085,1.40,1.70,2.01) if z<h-.04]
    columns = min(24,max(4,round(w/.118)))
    colors = ("AE4347","254C6B","DFB948","448E73","BE653B","E2D2B3","364C49")
    if not island:
        box("Cooler back",(0,d*.42,h*.50),(w,.046,h),shade,root)
    for s in (-1,1):
        box("End panel",(s*(w-.038)/2,0,h/2),(.037,d,h),shade,root)
        box("Shelf trim",(s*(w-.038)/2,-d/2,h/2),(.024,.021,h-.02),LIGHT,root)
    for i,z in enumerate(levels):
        box("Shelf deck",(0,0,z-.019),(w,d,.038),shade,root)
        box("Price strip",(0,-d/2,z-.018),(w,.017,.022),LIGHT,root)
        height = min(.20,h-z-.065)
        if height<.06:
            continue
        for j in range(columns):
            x = (.5+j-columns/2)*(w-.077)/columns
            if interactive and i==3 and abs(x)<.18:
                continue
            color = colors[(i*2+j//2)%len(colors)]
            for sign in ((-1,1) if island else (-1,)):
                pos = (x,sign*(d/2-.108),z+height/2)
                if interactive:
                    cyl("Cold stock",pos,.039,height,color,root)
                    cyl("Rim",(x,pos[1],z+height-.004),.04,.009,METAL,root)
                else:
                    box("Stock",pos,((w-.09)/columns*.86,.145,height),color,root)
    box("Top panel",(0,0,h-.042),(w,d,.083),shade,root)


def fixture(name,f,root):
    w,d,h = f["local_width"],f["local_depth"],f["size"][2]
    shade = COLORS[f["color"]]
    form = f["form"]
    if form=="portal":
        return doorway(root,name,f)
    if f.get("label") and form in (*DISPLAYS,"island"):
        shelving(root,w,d,h,shade,f.get("interactive",False),form=="island")
    elif form=="partition":
        box("Divider",(0,0,h/2),(w,d,h),shade,root)
    elif form in DISPLAYS:
        stock(root,w,d,shade,h)
    elif form in SURFACES:
        box("Working surface",(0,0,h-.035),(w,d,.07),shade,root)
        if form in ("table","desk"):
            for i in (-1,1):
                for j in (-1,1):
                    box("Leg",(i*w*.44,j*d*.38,(h-.07)/2),(.065,.065,h-.07),"80523C",root)
        else:
            box("Cabinet",(0,0,(h-.07)*.5),(w-.08,d-.075,h-.07),"40665E",root)
            for i in (-1,0,1):
                box("Front panel",(i*(w-.1)/3,-d*.458,h*.46),((w-.15)/3,.032,h*.77),"49756B",root)
            box("Foot rail",(0,-d*.47,.104),(w-.04,.039,.053),METAL,root)
    elif form=="window":
        window(root,0,0,w,1.46)
    elif form=="seat":
        box("Seat",(0,0,h-.04),(w,d,.08),shade,root)
        box("Seat back",(0,d*.47,h+.19),(w,.05,.51),shade,root)
        for i in (-1,1):
            for j in (-1,1):
                box("Leg",(i*.2,j*.2,(h-.08)/2),(.044,.044,h-.08),INK,root)


def dress_wall(root,treatment,span):
    """Keep visible geometry and the names projected into the photos on the same pieces of set."""
    kind=treatment["kind"]
    shade=COLORS[treatment["color"]]
    label=treatment["appearance"]
    if kind=="plain":
        for part in root.children:
            if part.name.startswith("Wall finish"):
                part["landmark"]=label
        return
    def board(name,x,y,z,w,d,h,tint):
        item=box(name,(x,y,z),(w,d,h),tint,root)
        item["landmark"]=label
        return item
    if kind=="glass window":
        width=min(2.7,span*.61)
        window(root,0,-.073,width,1.6)
        for part in root.children:
            if part.name.startswith("Glass"):
                part["landmark"]=label
        for i in (-1,1):
            board("Window surround",i*(width/2+.072),-.11,1.59,.11,.06,1.84,shade)
        board("Lower ledge",0,-.136,.76,width+.31,.2,.062,LIGHT)
    elif kind=="shelves":
        width=min(2.64,span*.58)
        for i in range(4):
            z=1.+.39*i
            board("Wall shelf",0,-.14,z,width,.23,.035,shade)
            for j in range(10):
                size=.14+.034*((i+j*3)%5)
                board("Display stock",(-.45+j*.1)*width,-.14,z+.02+size/2,
                      .071+.015*(j%4),.092,size,(LIGHT,"966F58",INK,"778F81")[j%4])
    elif kind=="wall panels":
        for i in range(13):
            board("Wall detail",(i-6)*span/13,-.052,1.23,.033,.045,2.41,shade)
    else:
        count=3 if kind=="gallery" else 1
        width=.62 if count==3 else 1.55
        height=.89 if count==3 else 1.04
        for i in range(count):
            x=(i-(count-1)*.5)*.81
            board("Picture frame",x,-.059,1.72,width,.044,height,shade)
            board("Mat",x,-.09,1.72,width-.056,.023,height-.06,LIGHT)
            board("Print",x,-.117,1.72,width-.15,.018,height-.17,
                  ("6D8186","8D8B7E","84746B")[i])
            if kind=="gallery":
                oval("Portrait",(x,-.135,1.83),(.125,.014,.157),"D9D3BD",root)
                oval("Portrait",(x,-.135,1.52),(.209,.015,.117),INK,root)
            elif kind=="pin board":
                for j in range(5):
                    board("Memo",x-.5+.25*j,-.136,1.61+.25*(j%2),.195,.01,.25,LIGHT)


def build(world):
    room = world["room"]
    w,d,h = room["width"],room["depth"],room["height"]
    box("Floor",(0,0,-.035),(w+.11,d+.10,.066),"ADA799")
    box("Ceiling",(0,0,h+.025),(w+.11,d+.10,.052),"EEECE5")
    for k in range(-4,5):
        box("Grout X",(k*.6,0,-.001),(.009,d,.001),"968E82")
        box("Grout Y",(0,k*.6,-.001),(w,.009,.001),"968E82")
    walls = {}
    for label,size,pos,yaw,shade in (("back",w,(0,d*.5),0,"DFD5BC"),("front",w,(0,-d*.5),pi,"CEDCD8"),
                  ("left",d,(-w*.5,0),pi/2,"E5DCCB"),("right",d,(w*.5,0),-pi/2,"BECFCB")):
        doors = []
        for f in room["fixtures"].values():
            if f["form"]=="portal" and f["wall"]==label:
                x,y = f["xy"]
                doors.append(({"back":x,"front":-x,"left":y,"right":-y}[label],f["local_width"],f["size"][2]))
        walls[label] = wall(label,size,h,pos,yaw,doors,shade)
        walls[label]["description"] = room["walls"].get(label,"Plain interior wall")
        if not doors and label in room.get("backdrops",{}):
            dress_wall(walls[label],room["backdrops"][label],size)
        elif not doors and not room.get("sketch"):
            frame = box(label+" landmark",(.08,-.053,1.68),(1.17,.036,.74),
                        {"back":"768A70","left":"BD8653","right":"7EABC0","front":"90715F"}[label],walls[label])
            frame["landmark"] = walls[label]["description"]
            for s in (-1,1):
                box("Frame",(.08+s*.585,-.078,1.68),(.029,.04,.8),INK,walls[label])
                box("Frame",(.08,-.078,1.68+s*.383),(1.2,.04,.031),INK,walls[label])
    doors = {}
    for k,f in room["fixtures"].items():
        root = empty("Set • "+k,(*f["xy"],0))
        root.rotation_euler.z = f["yaw"]
        root["fixture"] = k
        root["description"] = f["appearance"]
        door = fixture(k,f,root)
        for piece in root.children:
            if piece.name.startswith(("Working surface","End panel","Top panel","Frame header",
                                      "Glass","Divider","Rack back","Rack end","Fascia")):
                piece["landmark"] = f.get("label") or f["appearance"]
        if door:
            doors[k] = door
    templates = prop_rig.append_assets({p["model"]["asset"] for p in world["objects"].values() if p["model"].get("asset")})
    props,signals,lids = {},{},{}
    for name,prop in world["objects"].items():
        data = prop["model"]
        root = props[name] = empty("Prop • "+name)
        root["story_prop"] = name
        root["story_size"] = list(data["size"])
        root["description"] = prop["appearance"]
        root["model_revision"] = data["revision"]
        if data["form"]=="flat_card":
            box("Foil border",(.029,0,.0026),(.008,.052,.00045),"EFB84B",root)
            box("Foil border",(.021,0,.0026),(.003,.052,.00045),"F4DFA6",root)
        if data.get("asset"):
            prop_rig.instance(templates[data["asset"]],root,name+" mesh",data["scale"])
        if "lid_angle" in data:
            pivot=data["anchors"]["hinge"]
            lids[name]=empty(name+" • Cover pivot",pivot,root)
            lids[name]["story_lid"]=name
        for tag,pt in data["anchors"].items():
            moving=tag=="pull" and name in lids
            if moving:
                pt=[v-o for v,o in zip(pt,pivot)]
            node = empty(name+" • "+tag,pt,lids[name] if moving else root)
            node.empty_display_size = .016
        for p in data.get("parts",[]):
            size,pos,color = p["size"],p["pos"],p["color"]
            label = name+" • "+p["label"]
            parent=root
            if p.get("lid"):
                pos=[v-o for v,o in zip(pos,pivot)]
                parent=lids[name]
            if p["shape"]=="box":
                ob = box(label,pos,size,color,parent)
            elif p["shape"]=="oval":
                ob = oval(label,pos,tuple(x/2 for x in size),color,parent)
            else:
                ob = cyl(label,pos,size[0]/2,size[2],color,parent)
            if p.get("tilt"):
                ob.rotation_euler.y = p["tilt"]
            if p.get("yaw"):
                ob.rotation_euler.z = p["yaw"]
            if p.get("indicator"):
                w,h,_ = size
                mesh = box(name+" • Active",(pos[0],pos[1],pos[2]+.003),
                           (w*1.02,h*1.04,max(size[2],.004)),
                           "FF2E20" if data["form"]=="hand_tool" else "47F697",root)
                signals[name] = mesh
    return doors,props,signals,walls,lids
