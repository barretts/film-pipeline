"""Build each named location once. Marks and prop geometry share the same local coordinates."""
import math
import re
import bpy
from mathutils import Vector
from takefive import stage


def build_prop(name, spec):
    """One editable stand-in for a declared object. Its origin is the grip."""
    root = stage.empty("Prop / "+name)
    text = f"{name} {spec['appearance']}".lower()
    shade = spec["shade"]
    brass = "DEA83F"
    if re.search(r"\bkey\b",text):
        # The key and tag hang from the same ring throughout the edit.
        for i in range(16):
            a,b = math.tau*i/16,math.tau*(i+1)/16
            stage.bar("Ring",(.023*math.cos(a),0,.023*math.sin(a)),
                      (.023*math.cos(b),0,.023*math.sin(b)),.0038,brass,root)
        if "fob" in text or "tag" in text:
            tag = stage.box("Fob",(0,0,-.086),(.083,.009,.083),shade,root)
            tag.rotation_euler.y = math.pi/4 if "diamond" in text else 0
            stage.bar("Loop",(0,0,-.016),(0,0,-.05),.008,shade,root)
        stage.bar("Key",(0,-.012,-.016),(.028,-.012,-.120),.006,brass,root)
        stage.box("Teeth",(.035,-.012,-.108),(.025,.009,.017),brass,root)
    elif "pendant" in text:
        for side in (-1,1):
            stage.bar("Chain",(side*.055,0,.18),(0,0,-.044),.002,brass,root)
            wing = stage.oval("Charm",(side*.018,0,-.056),(.026,.009,.009),brass,root)
            wing.rotation_euler.y = -side*.5
    elif "wristband" in text:
        for x,stripe in ((-.035,"E08396"),(.035,"467ECB")):
            stage.box("Band",(x,0,-.065),(.041,.006,.15),"F3F2EB",root)
            stage.box("Stripe",(x,-.004,-.065),(.009,.004,.15),stripe,root)
    else:
        stage.box(name,(0,0,-.058),(.159,.009,.097),shade,root)
        if "seal" in text:
            stage.oval("Seal",(0,-.006,-.055),(.015,.005,.015),"D4A94D" if "gold" in text else "AB2532",root)
    if "size_cm" in spec:
        bpy.context.view_layer.update()
        corners = [obj.matrix_local @ Vector(point) for obj in root.children for point in obj.bound_box]
        extent = [max(p[i] for p in corners)-min(p[i] for p in corners) for i in range(3)]
        root.scale = [cm/(100*width) for cm,width in zip(spec["size_cm"],extent,strict=True)]
    return root


def insert_mark(shot, room):
    place = shot["placement"]
    if place=="lock":
        return room["marks"]["door"]+Vector((-.45*room["sign"],.49,.88))
    if room.get("kit")=="reception" and place=="table":
        return room["marks"]["work"]+Vector((0,.64,1.048))
    return room["marks"]["work"]+Vector((0,.66,{"table":.884,"palm":1.07,"hanging":1.32}[place]))


def insert_support(shot, room, cast):
    """Support a detail shot with a lock or hand, inside its own cut."""
    pos = insert_mark(shot,room)
    if shot.get("slide") and shot.get("objects"):
        from prop_rig import insert_point
        track = next((o for o in shot["objects"].values() if o["interaction"]=="slide"),None)
        if track:
            pos = insert_point(track,room,shot)
    root = stage.empty(shot["id"]+" / Insert")
    if shot["placement"]=="lock":
        stage.oval("Keyhole",(0,.054,.007),(.041,.034,.068),"A7834B",root)
        stage.bar("Pin",(0,0,0),(0,.056,0),.009,"513A2A",root)
    elif shot["placement"]=="palm":
        actor = cast.get(next(iter(shot["props"].values())),{})
        skin = actor.get("skin","BE9370")
        stage.oval("Palm",(0,-.064,-.05),(.082,.106,.033),skin,root)
        for i in range(4):
            stage.oval("Finger",((i-1.5)*.034,.032,-.039),(.018,.066,.019),skin,root)
        stage.oval("Thumb",(-.072,-.062,-.028),(.022,.057,.021),skin,root)
        stage.bar("Cuff",(0,-.12,-.065),(0,-.48,-.09),.075,actor.get("coat","445563"),root)
    elif shot.get("slide"):
        for i,name in enumerate(shot["hands"]):
            actor = shot.get("cuffs",{}).get(name) or cast[name]
            side = 1 if i==0 else -1
            hand = stage.empty("Slide" if i==0 else "Receive", (0,0,0),root)
            skin = actor["skin"]
            stage.oval("Palm",(0,side*.134,.011),(.054,.068,.026),skin,hand)
            for j in range(4):
                stage.oval("Finger",((j-1.5)*.023,side*(.067+.009*abs(j-1)),0),(.012,.054,.012),skin,hand)
            stage.oval("Thumb",(side*.051,side*.099,.003),(.019,.044,.017),skin,hand)
            stage.bar("Cuff",(0,side*.175,.017),(0,side*.53,.068),.056,actor["coat"],hand)
            if i:
                hand.location = (.065,-.221,0)
            else:
                hand["slides_prop"] = True
    elif shot.get("objects") and shot.get("hands"):
        from prop_rig import pickup_hand, insert_point
        track = next((o for n,o in shot["objects"].items() if n in shot["props"] and o["start"]!=o["end"]),None)
        if track:
            pos = insert_point(track,room,shot)
            for i,name in enumerate(shot["hands"]):
                if track["interaction"]!="handoff" and i:
                    break
                left = not i if track["interaction"]=="handoff" else shot.get("hand_edge")=="left"
                side = -1 if left else 1
                pickup_hand(root,shot["cuffs"][name],side,name)
    return root,pos


def build(name, spec, offset):
    root = stage.empty(name, (offset,0,0))
    sign = -1 if spec["door_side"]=="left" else 1
    outdoor = spec["kind"] in ("street","snow_exterior")
    snowy = spec["kind"] in ("radio_room","snow_exterior")
    door_x, work_x = 1.65*sign, -1.32*sign
    furnished = bool(spec.get("furniture"))
    def box(label, pos, size, color, parent=root):
        return stage.box(name+" / "+label, pos, size, color, parent)
    def oval(label, pos, size, color):
        return stage.oval(name+" / "+label, pos, size, color, root)
    def wall_section(left, right, z, height):
        box("Wall", ((left+right)/2,1.74,z), (right-left,.18,height), "83979D" if snowy else "C4BBAA")
    box("Ground", (0,0,-.08), (17,14,.16), "C5D2D6" if spec["kind"]=="snow_exterior" else "858785")
    # A physical gap behind the animated leaf allows a person to cross the threshold.
    wall_section(-6,door_x-.67,1.8,3.6)
    wall_section(door_x+.67,6,1.8,3.6)
    wall_section(door_x-.67,door_x+.67,2.98,1.24)
    for side in (-1,1):
        box("Door casing", (door_x+side*.663,1.61,1.17), (.086,.18,2.34), "46545B")
    box("Door casing", (door_x,1.61,2.34), (1.41,.18,.10), "46545B")
    pivot = stage.empty(name+" / Door hinge",(door_x+sign*.62,1.66,0),root)
    box("Door leaf",(-sign*.62,0,1.14),(1.24,.10,2.28),spec["door_hex"],pivot)
    for y in (-.065,.065):
        box("Door glazing",(-sign*.62,y,1.66),(.50,.045,.49),"BDD3D5",pivot)
        box("Door handle",(-sign*1.07,1.5*y,.99),(.19,.08,.04),"D1BD87",pivot)
    box("Beyond the doorway",(door_x,4.70,1.30),(8,.15,3.20),"CEDBDE" if snowy else "A9B9B7")
    kit = spec.get("kit","street" if outdoor else "office")
    reception = kit=="reception"
    wx = work_x
    if reception:
        box("Upper reverse",(0,-6.84,4.14),(12,.18,1.1),"164C50")
        box("Upper wall",(0,1.74,4.14),(12,.18,1.1),"164C50")
        box("Teal key wall",(wx,1.57,2.33),(5.0,.10,4.7),"104344")
        for col in range(-5,6):
            x = wx+col*.22
            box("Brass rail",(x,1.49,1.8),(.012,.028,1.42),"D5A153")
            for row in range(5):
                z = 1.27+row*.26
                box("Brass hook",(x,1.46,z),(.06,.045,.036),"F4BA64")
                box("Key tag",(x,1.45,z-.064),(.036,.015,.08),"C48742")
        for side in (-1,1):
            oval("Globe",(wx+side*1.45,1.33,1.93),(.17,)*3,"FFE4A3")
            box("Marble column",(wx+side*2.2,-5.8,2.3),(.55,.55,4.6),"255053")
            box("Glass entry",(wx+side*.95,-6.49,1.95),(1.88,.08,3.9),"315079")
            box("Entry handle",(wx+side*.15,-6.39,1.42),(.045,.08,.85),"DFA84D")
    elif kit=="bedroom":
        # Leave a gap between the drapes. The window stays on the same wall on every cut.
        box("Night window",(wx,1.58,1.76),(2.5,.08,2.76),"435876")
        for side in (-1,1):
            for i in range(9):
                box("Velvet fold",(wx+side*(.22+i*.14),1.47-.05*(i%2),1.62),(.155,.10,3.22),
                    "144449" if i%2 else "226169")
        if not furnished:
            bed = wx-sign*1.98
            box("Walnut headboard",(bed,1.51,.8),(1.98,.14,1.60),"573521")
            box("Bed frame",(bed,.26,.27),(1.91,2.38,.43),"71462E")
            box("Linen",(bed,.26,.54),(1.92,2.37,.21),"F3EFE4")
            box("Velvet runner",(bed,-.53,.65),(1.96,.54,.05),"2B6162")
            for side in (-1,1):
                oval("Pillow",(bed+side*.46,1.06,.69),(.43,.34,.13),"FFFAE6")
                lx = bed+side*1.32
                box("Bedside cabinet",(lx,1.18,.36),(.63,.55,.72),"7B4F30")
                oval("Lamp stem",(lx,1.18,.98),(.074,.074,.31),"CE9247")
                oval("Gold shade",(lx,1.18,1.33),(.24,.24,.22),"FFCE74")
            box("Oak table",(wx,.45,.825),(.68,.59,.069),"946341")
            box("Table stem",(wx,.45,.4),(.12,.12,.8),"61402B")
        box("Reverse paneling",(wx,-6.69,1.50),(5.45,.11,3),"624432")
        for x in (-.87,.87):
            oval("Reading lamp",(wx+x,-6.48,1.74),(.155,.12,.17),"FFDC87")
    elif kit=="corridor":
        for y in (1.59,-6.65):
            inset = -.075 if y>0 else .075
            box("Peacock wall",(2.4,y,1.8),(6.72,.08,3.6),"16414C")
            for i in (-1,0,1):
                x = wx+1.94*i
                box("Walnut panel",(x,y+inset,1.12),(1.13,.06,2.24),"6D432D")
                box("Room plaque",(x,y+2*inset,1.49),(.26,.04,.12),"E3B965")
                oval("Sconce",(x+.92,y+inset,1.76),(.145,.12,.18),"FFCB69")
        box("Runner",(0,.06,.011),(11.4,1.23,.018),"924A44")
    elif kit=="kitchen":
        box("Glazed tile",(wx,1.55,1.44),(5.40,.10,2.88),"BCD0C6")
        for side in (-1,1):
            for i in range(3):
                x = wx+side*(1.02+.62*i)
                box("Cupboard",(x,1.41,2.04),(.595,.24,.95),"346A60")
                box("Grill pull",(x-side*.18,1.265,1.82),(.036,.065,.22),"DFBB78")
                box("Base unit",(x,1.36,.42),(.60,.50,.84),"38695E")
                box("Stone top",(x,1.35,.86),(.62,.55,.06),"F0E6D3")
        box("Window",(wx,1.44,1.99),(1.33,.11,1.4),"92B6C6")
        box("Window bar",(wx,1.34,1.99),(.045,.07,1.4),"F9EAC7")
        if not furnished:
            box("Kitchen island",(wx,.35,.40),(2.39,.54,.8),"326254")
            box("Island top",(wx,.35,.828),(2.5,.68,.065),"EEE3CE")
        box("Reverse shelving",(wx,-6.61,1.66),(3.55,.24,1.86),"875837")
        for z in (1.14,1.67,2.20):
            box("Shelf",(wx,-6.43,z),(3.51,.28,.05),"C5915B")
            for x in (-1.1,-.75,-.40,.55,.90):
                oval("Ceramic bowl",(wx+x,-6.41,z+.1),(.154,.114,.098),"EEDDBA")
    elif kit in ("office","street","counter"):
        box("Window surround",(wx,1.60,1.80),(1.99,.13,1.03),"465961")
        box("Daylight window",(wx,1.49,1.80),(1.84,.055,.88),"C8E0DF")
        box("Mullion",(wx,1.44,1.80),(.055,.06,.91),"64787A")
    if outdoor:
        box("Pavement",(0,-.25,-.010),(13,3.8,.04),"DFE6E7" if snowy else "A4A19A")
        box("Curb",(0,-2.10,-.01),(13,.13,.11),"CCD6D4")
        for x in (-3.4,3.4):
            box("Downpipe",(x,1.55,1.52),(.10,.10,3.04),"586A70")
        if snowy:
            for i in range(7):
                oval("Snowbank",(-3.8+i*1.28,1.33,.04),(.80,.26,.18),"DBE6E5")
    else:
        wall = "899FA5" if snowy else "C6BDAC"
        for side in (-1,1):
            box("Side wall",(side*5.94,-2.52,1.80),(.17,8.7,3.6),wall)
        box("Reverse wall",(0,-6.84,1.80),(12,.17,3.60),wall)
        box("Ceiling",(0,-2.50,4.68 if reception else 3.64),(12,8.85,.13),"C5CAC5")
        box("Reverse wall trim",(0,-6.72,.81),(12,.07,.075),"748687" if snowy else "A69983")
        if kit=="office":
            box("Notice board",(1.2,-6.7,1.58),(1.45,.10,.70),"667575")
            for x,z in ((.78,1.65),(1.13,1.53),(1.52,1.62)):
                box("Notice",(x,-6.63,z),(.23,.015,.31),"D5CDAD")
            color = "576A73" if snowy else "8E694E"
            if not furnished:
                box("Worktop",(wx,.36,.81),(1.72,.66,.095),color)
                for x in (-.73,.73):
                    box("Desk support",(wx+x,.37,.39),(.10,.58,.78),"5B6363")
                box("Desk apron",(wx,.085,.59),(1.59,.075,.35),color)
        if reception and not furnished:
            box("Reception ledge",(wx,.23,.99),(4.8,.44,.07),"784429")
            box("Walnut fascia",(wx,.045,.54),(4.78,.08,.9),"693925")
            box("Brass trim",(wx,.002,.94),(4.78,.016,.032),"DAA651")
        elif kit=="office" and not furnished:
            box("Seat",(wx,.94,.43),(.43,.44,.07),"49575C")
            box("Seat back",(wx,1.13,.76),(.42,.075,.65),"49575C")
            for x in (-.16,.16):
                for y in (-.15,.15):
                    box("Chair leg",(wx+x,.94+y,.21),(.044,.044,.42),"4B5456")
            box("Cabinet",(3.18*-sign,1.25,.81),(.67,.47,1.62),"7E8987")
        if spec["kind"]=="radio_room":
            box("Transceiver",(wx+.24,.37,.98),(.57,.32,.25),"374348")
            box("Radio display",(wx+.24,.197,1.00),(.28,.025,.095),"7DA598")
            stage.bar("Microphone stem",(wx-.37,.33,.85),(wx-.23,.25,1.35),.021,"3F4847",root)
            oval("Microphone",(wx-.22,.24,1.41),(.062,.056,.083),"384546")
        elif kit=="office" and not furnished:
            box("Desk blotter",(wx-.20,.33,.872),(.58,.39,.012),"3E5359")
            box("Documents",(wx+.34,.39,.887),(.31,.24,.035),"E1D8BB")
    if not furnished and (kit=="counter" or (kit in ("street","neutral","corridor") and spec.get("support"))):
        box("Plinth",(wx,.37,.41),(1.41,.54,.82),"80644E")
        box("Top",(wx,.37,.828),(1.55,.69,.065),"B5B7B5" if outdoor else "9C7354")
    marks = {"door":(door_x,1.04,0),"outside":(door_x,2.27,0),"visitor":(wx*.44,-.38,0),
             "staff":(wx,.93,0),"work":(wx,-.21,0),"center":(0,-.23,0),"left":(-2,-.17,0),
             "right":(2,-.17,0),"far":(-sign*2.12,-.48,0)}
    marks["staff_back"] = (wx,1.31,0)
    if reception:
        marks.update(far=(wx,-3.25,0),work=(wx,-.39,0),staff=(wx,.97,0))
    if furnished:
        marks.update(work=(wx,-.46,0),staff=(wx,1.02,0),visitor=(wx,-.46,0))
        if kit=="bedroom":
            marks.update(work=(wx,.04,0),staff=(wx-.54,.56,0))
    if outdoor:
        marks.update(door=(door_x,.80,0),outside=(door_x,.69,0))
    for key, xyz in marks.items():
        marker = stage.empty(name+" / "+key, xyz, root)
        marker.empty_display_type = "PLAIN_AXES"
    props = {"microphone":Vector((offset+wx-.22,.24,1.41))} if spec["kind"]=="radio_room" else {}
    return {"root":root,"hinge":pivot,"sign":sign,"exterior":outdoor,"props":props,"kit":kit,
            "marks":{k:Vector((x+offset,y,z)) for k,(x,y,z) in marks.items()},"offset":offset}
