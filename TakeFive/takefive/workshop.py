"""Bounded, measurable components for one production's stage. Units are metres."""
import math
from .script import digest

COLORS = {"red":"BE2528","orange":"E77422","gold":"D7A749","yellow":"F3D238","green":"449558",
          "teal":"198A8B","blue":"2177D1","navy":"233F61","violet":"8245B5","brown":"83563E",
          "ivory":"ECE2C8","black":"232632","silver":"B3C2CA","white":"F1F3E9","pink":"DA6B8F"}
# Object origin is centered in plan on its supporting surface. Local +Z is up.
SIZES = {
    "can":(.067,.067,.165),"cylinder":(.075,.075,.13),"hand_tool":(.077,.155,.175),
    "reader":(.122,.192,.076),"screen":(.29,.19,.046),"flat_card":(.0856,.054,.0024),
    "round":(.08,.08,.08),"packet":(.10,.032,.16),"block":(.09,.055,.06),"flat":(.09,.053,.009),
    "box":(.17,.12,.094),"paper":(.21,.27,.001),"bell":(.085,.085,.09),
    "bottle":(.071,.071,.224),"cup":(.084,.084,.109),"key":(.065,.028,.005),
    "phone":(.078,.155,.011),"envelope":(.182,.11,.005),"book":(.15,.207,.036),
    "bag":(.245,.093,.248),"lamp":(.21,.21,.35),"small_case":(.066,.068,.052)}
DEFAULT_MESH = {"bottle":"water_bottle","cup":"mug","phone":"phone_up","envelope":"invitation",
                "key":"key","book":"journal","bag":"handbag","lamp":"lamp","paper":"letter",
                "small_case":"ring_box"}


HINGED = ("small_case","box","book")


def hinged_model(form,shade,size):
    """Closed dimensions in metres. The far edge stays attached as the cover lifts."""
    if form not in HINGED:
        raise ValueError(f"Select a hinged case, box or book to animate a hinge on {form}")
    w,d,h=size
    book=form=="book"
    joint=h*(.87 if book else .52)
    pivot=[0.,d/2,joint]
    parts=[]
    def panel(label,position,extent,color,lid=False):
        parts.append(dict(shape="box",label=label,pos=list(position),size=list(extent),color=color,lid=lid))
    if book:
        panel("Backing",(0,0,h*.065),(w,d,h*.13),shade)
        panel("Page block",(0,0,h*.50),(w*.95,d*.96,h*.74),"F6EED6")
        panel("Spine",(0,d*.479,joint/2),(w,d*.042,joint),shade)
    else:
        rim=min(w,d)*.065
        panel("Base",(0,0,joint*.15),(w,d,joint*.30),shade)
        panel("Lining",(0,0,joint*.49),(w-rim*2,d-rim*2,joint*.38),"263449")
        for sign in (-1,1):
            panel("Side",(sign*(w-rim)/2,0,joint*.65),(rim,d,joint*.70),shade)
            panel("Edge",(0,sign*(d-rim)/2,joint*.65),(w-rim*2,rim,joint*.70),shade)
        panel("Inner panel",(0,0,joint-h*.009),(w*.86,d*.86,h*.018),"344363",True)
        panel("Catch",(0,-d*.5,joint+h*.05),(w*.19,d*.042,h*.12),"CFD4DA",True)
    panel("Cover",(0,0,(h+joint)*.5),(w,d,h-joint),shade,True)
    # An X rotation of -90 degrees raises the local -Y leading edge to vertical.
    anchors=dict(grip=[w*.28,0.,joint*.45],target=[0.,0.,h],base=[0.,0.,0.],
                 hinge=pivot,pull=[0.,-d/2,joint])
    value=dict(form=form,color=shade,size=list(size),parts=parts,anchors=anchors,
               lid_angle=math.radians(-107 if book else -102))
    value["revision"]=digest(value)[:16]
    return value


def blueprint(spec,library=None,*,operations=()):
    form = spec["form"]
    shade = COLORS[spec["color"]]
    asset = spec.get("asset",DEFAULT_MESH.get(form))
    if set(operations)&{"open","close"}:
        return hinged_model(form,shade,SIZES[form])
    if asset and asset!="build":
        if library is None:
            from .prop_library import catalog
            library = catalog()
        data = library.model(asset)
        data["form"] = form
        data["color"] = shade
        data["anchors"].setdefault("grip",[0,0,data["size"][2]*.52])
        data["anchors"].setdefault("target",[0,0,data["size"][2]])
        return data
    w,d,h = SIZES[form]
    grip = [0.,0.,h*.5]
    target = [0.,0.,h]
    parts = []
    def part(shape,label,pos,size,color,**kw):
        parts.append(dict(shape=shape,label=label,pos=list(pos),size=list(size),color=color,**kw))
    def block(*args,**kw):
        part("box",*args,**kw)
    def tube(label,z,dia,height,color):
        part("tube",label,(0,0,z),(dia,dia,height),color)
    metal,ink,light = "D1DBDF","17222C","F6F3E8"
    if form in ("can","cylinder"):
        tube("Aluminium body",h*.49,w,h*.96,shade)
        tube("Neck",h*.97,w*.93,h*.056,metal)
        tube("Crimped rim",h*.993,w*.915,.002,metal)
        tube("Bottom seam",.003,w*.988,.003,metal)
        tube("Upper foil band",h*.825,w+.0008,.006,light)
        tube("Lower band",h*.18,w+.0008,.008,ink)
        part("oval","Pull tab",(0,0,h),(.013,.024,.0025),ink)
        for sign in (-1,1):
            block("Diagonal flash",(0,sign*d*.495,h*.52),(.013,.001,.068),light,tilt=-.29)
        target = [0,-d/2,h*.48]
    elif form=="envelope":
        # Hold the short edge. A grip offset along the counter depth can
        # put the paper out of reach for the person across the table.
        seam = "".join(f"{round(int(shade[i:i+2],16)*.59):02X}" for i in (0,2,4))
        block("Paper",(0,0,h*.45),(w,d,h*.9),shade)
        dx,dy=w*.48,d*.55
        for sign in (-1,1):
            block("Fold",(sign*dx/2,d*.46-dy/2,h*.95),
                  (math.hypot(dx,dy),.003,h*.1),seam,yaw=math.atan2(dy,sign*dx))
        grip = [w*.39,0.,h*.5]
    elif form=="flat_card":
        block("Plastic",(0,0,h/2),(w,d,h),shade)
        block("Chip",(-.022,.002,h+.0002),(.014,.011,.00045),"DBB458")
        block("Stripe",(0,.012,-.0002),(w-.002,.010,.00045),ink)
        for i in range(4):
            block("Embossed detail",(-.029+i*.017,-.012,h+.0001),(.011,.0014,.00022),light)
        grip = [-w*.41,0.,h*.5]
    elif form in ("screen","reader"):
        block("Housing",(0,0,h*.38),(w,d,h*.76),shade)
        block("Bezel",(0,0,h*.78),(w*.945,d*.965,h*.29),ink)
        block("Lit display",(0,d*.169,h*.94),(w*.78,d*.49,h*.082),"4099AF",indicator=True)
        for row in range(3):
            for col in range(4):
                block("Key",((col-1.5)*w*.20,-d*(.15+.113*row),h*.959),
                      (w*.164,d*.084,h*.068),("37A471" if row==2 else "D9AE3A") if col==3 else "526171")
        block("Contact area",(0,d*.165,h*.989),(w*.48,d*.2,h*.021),"7AC4D7")
        target = [0,d*.165,h]
    elif form=="hand_tool" and "press" in operations and "aim" not in operations:
        # A downward press needs a flat working face and a grip directly above it.
        # A tool aimed at a distant target instead has a forward aperture.
        w,d,h=.068,.046,.11
        block("Contact pad",(0,0,.003),(w-.003,d-.003,.006),ink)
        block("Foot",(0,0,.016),(w,d,.020),shade)
        tube("Collar",.029,.039,.008,metal)
        tube("Handle",.058,.025,.054,shade)
        part("oval","Grip",(0,0,.087),(.040,.040,.046),shade)
        grip,target=[0.,0.,.073],[0.,0.,h]
    elif form=="hand_tool":
        block("Stand",(0,-.033,.009),(.061,.072,.018),ink)
        block("Handle",(0,-.034,.075),(.037,.039,.13),shade)
        block("Trigger",(0,-.010,.106),(.024,.015,.030),"EF6332")
        block("Head",(0,.001,.144),(w,d-.01,.062),shade)
        block("Aperture",(0,d/2-.004,.142),(w*.81,.008,.042),ink)
        block("Emitter",(0,d/2+.0003,.144),(w*.73,.002,.005),"D22222",indicator=True)
        grip = [0.,-.034,.069]
        target = [0.,d/2,.144]
    elif form=="bell":
        tube("Rim",.006,w,.012,"D5A548")
        part("oval","Brass",(0,0,.032),(w*.91,w*.91,.068),shade)
        tube("Mount",.073,.017,.034,ink)
    elif form=="round":
        part("oval","Body",(0,0,h/2),(w,d,h),shade)
    else:
        block("Body",(0,0,h/2),(w,d,h),shade)
        block("Trim",(0,0,h),(w*.88,d*.68,.001),light)
    value = dict(form=form,color=shade,size=[w,d,h],anchors=dict(grip=grip,target=target,base=[0.,0.,0.]),parts=parts)
    value["revision"] = digest(value)[:16]
    return value


def check_model(item):
    if (len(item["size"])!=3 or not all(math.isfinite(v) and 0<v<=1.2 for v in item["size"])
            or len(item.get("parts",[]))>64):
        raise ValueError("Invalid prop size or part count")
    labels=["grip","target"]
    if "lid_angle" in item:
        labels.extend(("hinge","pull"))
        if (not -math.pi < item["lid_angle"] <= -math.pi/2 or
                not any(p.get("lid") for p in item["parts"]) or
                math.dist(item["anchors"]["hinge"],item["anchors"]["pull"])<.01):
            raise ValueError("Invalid hinge or missing cover")
    for label in labels:
        point = item["anchors"][label]
        if (len(point)!=3 or any(not math.isfinite(v) or abs(v)>span+.01
                                 for v,span in zip(point,item["size"]))):
            raise ValueError(f"Invalid prop {label}")
    return item
