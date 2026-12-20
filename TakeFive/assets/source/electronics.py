"""Electronics. Handsets, bases and laptop states share registration points."""
from registry import category

tech = category("Electronics")


def phone(m):
    m.slab("graphite",(0,0,.415),(7.42,15.4,.83),1.05)
    m.slab("pewter",(0,0,.409),(7.46,15.44,.62),1.08)
    m.slab("black",(0,0,.85),(7.37,15.35,.076),1.02)
    m.slab("screen",(0,0,.894),(7.03,15.01,.052),.87)
    m.slab("black",(0,6.95,.93),(2.47,.58,.036),.29)
    m.disk("smoke",(.81,6.95,.95),.16,.02)
    for sign,y,l in ((-1,2.13,1.33),(-1,3.87,1.33),(1,2.41,2.28)):
        m.box("iron",(3.79*sign,y,.4),(.18,l,.21),.072)
    m.box("black",(0,-7.714,.4),(.89,.062,.22),.031)
    for side in (-1,1):
        for i in range(5):
            m.disk("black",(side*(1+i*.325),-7.72,.404),.089,.033,(90,0,0),n=10)
    # Side rails keep the camera lenses clear of the table.
    m.slab("teal",(0,0,-.042),(7.29,15.32,.176),1.01)
    m.slab("iron",(1.28,5.28,-.136),(3.91,3.89,.027),.77)
    for x,y in ((.45,6.12),(2.1,6.12),(2.1,4.47)):
        m.disk("steel",(x,y,-.148),.737,.031)
        m.disk("black",(x,y,-.165),.645,.019)
        m.disk("screen",(x,y,-.176),.368,.014)
    m.disk("cream",(.45,4.47,-.15),.31,.028)
    for x in (-3.14,3.14):
        m.slab("rubber",(x,0,-.145),(.24,13.65,.079),.11)
    m.anchor("grip",(0,-1.3,.4))
    m.anchor("screen",(0,0,.92))


@tech("Mobile phone","smartphone cell phone screen message",52,-28)
def phone_up(m):
    phone(m)
    m.anchor("base",(0,0,-.1845))


@tech("Mobile phone face down","smartphone cell phone teal camera",52,23)
def phone_down(m):
    with m.at(rotate=(0,180,0)):
        phone(m)
    m.anchor("base",(0,0,-.96))


@tech("Two way radio","walkie talkie handset transceiver portable security",16,25)
def radio(m):
    m.box("graphite",(0,0,6.3),(5.85,3.92,12.6),.78,5)
    m.slab("rubber",(0,0,.51),(5.94,4.04,1.02),.83)
    m.box("rubber",(0,1.87,6.38),(3.91,.61,10.73),.28)
    m.slab("rubber",(0,0,11.62),(6.01,4.07,1.38),.71)
    for i in range(6):
        m.box("black",(0,-1.96,7.31+i*.521),(4.62,.27,.295),.13)
    for i in range(4):
        m.box("rubber",(2.923,-.14,2.02+i*.56),(.137,2.57,.35),.063)
    m.box("black",(0,-1.95,5.46),(4.52,.33,2.25),.16)
    m.box("mist",(0,-2.12,5.46),(4.12,.065,1.85),.03)
    for i in range(4):
        m.box("ink",(-1.56+.31*i,-2.16,5.04+.13*i),(.18,.043,.32+.26*i))
    for i,color in enumerate(("coral","smoke","teal")):
        m.box(color,(-1.45+1.45*i,-2,3.22),(1.23,.39,.98),.18)
    m.box("coral",(-2.95,0,8.57),(.43,1.78,3.38),.2)
    with m.at((-1.69,.19,12.52)):
        m.lathe("rubber",[(0,.799),(.98,.797),(1.44,.54),(8.03,.304),(8.12,.235)])
    for x in (.38,1.95):
        m.disk("black",(x,.22,13.17),.675,1.38,n=16)
        m.disk("amber",(x,.22,13.89),.47,.09)
    m.anchor("grip",(0,0,5.86))
    m.anchor("dock",(0,0,0))


@tech("Radio charging dock","walkie talkie base cradle charger security",36,29)
def radio_dock(m):
    m.box("rubber",(0,0,.64),(9.17,7.47,1.28),.57)
    m.slab("graphite",(0,0,1.27),(9.48,7.74,1.77),.97)
    for s in (-1,1):
        m.box("iron",(3.89*s,0,2.85),(1.33,5.46,2.23),.29)
    m.box("iron",(0,3,3.48),(8.63,1.25,4.4),.44)
    m.box("iron",(0,-3.04,2.32),(8.63,1.22,1.37),.41)
    m.box("teal",(0,-3.88,1.35),(2.4,.085,.3),.041)
    m.surface("dock",(0,0,2.155),6.4,4.56)
    m.anchor("dock",(0,0,2.155))


def knob(m,x,z,r):
    m.disk("black",(x,0,z),r*1.16,.59,(90,0,0))
    m.disk("pewter",(x,-.65,z),r,1.47,(90,0,0))
    m.disk("iron",(x,-1.41,z),.88*r,.12,(90,0,0))
    m.box("cream",(x,-1.5,z+.61*r),(.11*r,.066,.5*r))


@tech("Shortwave receiver","radio desk transceiver tuner dial broadcast",21,29)
def receiver(m):
    for x in (-12,12):
        for y in (-8,8):
            m.disk("rubber",(x,y,.58),1.26,1.16)
    m.box("graphite",(0,0,6.26),(31.5,21,10.7),.67)
    for x in (-15.74,15.74):
        m.box("walnut",(x,0,6.2),(1.69,21.45,11.1),.4)
    for i in range(13):
        m.box("black",(5+.55*i,-.96,11.6),(.33,9.47,.11),.05)
    with m.at((0,-10.51,0)):
        m.box("iron",(0,0,6.32),(29.8,.69,9.89),.32)
        m.box("black",(-4.92,-.39,7.4),(17.06,.41,5.25),.2)
        m.box("amber",(-4.92,-.61,7.4),(16.36,.07,4.46))
        for i in range(31):
            m.box("ink",(-12.42+i*.5,-.656,8.4),(.101,.033,1.46 if i%5==0 else .64))
        m.box("wax",(-6.5,-.69,7.45),(.17,.065,4.28))
        m.box("ink",(-4.92,-.65,6.36),(15.55,.039,.117))
        for i in range(8):
            m.box("cream" if i<6 else "coral",(-12.39+i*2.02,-.72,3.44),(1.72,1.05,1.22),.125)
        with m.at((0,-.38,0)):
            knob(m,9.86,6.43,3.25)
            knob(m,4.94,3.68,1.031)
    m.anchor("tune",(9.86,-12.3,6.43))


@tech("Broadcast microphone","retro radio studio microphone mic stand",17,21)
def microphone(m):
    m.lathe("graphite",[(0,7.12),(.4,7.53),(1.61,7.04),(2.25,3.44),(2.45,2.18)])
    m.disk("brass",(0,0,2.56),1.91,.75)
    m.disk("pewter",(0,0,7.39),1.04,9.51)
    m.tube("chrome",[(-5.44,0,20.5),(-5.44,0,13.3),(-5.01,0,12.51),(-4.18,0,12.1),
                     (4.18,0,12.1),(5.01,0,12.51),(5.44,0,13.3),(5.44,0,20.5)],.53)
    for s in (-1,1):
        m.disk("brass",(s*5.26,0,20.6),1.27,2.39,(0,90,0))
    with m.at((0,0,20.6),(-11,0,0)):
        m.box("pewter",(0,0,0),(8.8,6.83,13.7),3.24,8)
        for s in (-1,1):
            m.box("black",(0,s*2.87,0),(7.84,1.32,11.54),.653,5)
            for i in range(-5,6):
                m.box("chrome",(0,s*3.55,i*.96),(7.37,.54,.48),.217)
            m.box("steel",(0,s*3.78,0),(.85,.41,10.2),.193)
        m.disk("brass",(0,-3.97,-.37),1.08,.35,(90,0,0))
        m.anchor("capsule",(0,-3.54,0))


def keys(m,pitch):
    for row in range(5):
        y = pitch*(2-row)
        for i in range(14):
            if row==4 and 4<=i<=9:
                continue
            m.box("graphite",((i-6.5)*pitch,y,.158),(pitch-.156,pitch-.169,.395),.114,2)
    m.box("graphite",(0,-2*pitch,.158),(6*pitch-.156,pitch-.169,.395),.114,2)


def notebook(m,opened):
    m.slab("pewter",(0,0,.64),(32,21.36,1.24),1)
    m.slab("steel",(0,0,1.227),(31.88,21.2,.132),.96)
    with m.at((0,3.56,1.29)):
        keys(m,2)
    m.slab("pewter",(0,-6.34,1.311),(12.91,6.86,.064),.4)
    for x in (-11,11):
        m.rod("iron",(x-2.33,10.21,1.68),(x+2.33,10.21,1.68),.565)
    with m.at((0,10.47,1.715),(-106 if opened else 0,0,0)):
        m.slab("pewter",(0,-10.48,.38),(32,21.36,.68),1.06)
        m.slab("black",(0,-10.48,.049),(31.79,21.16,.136),.93)
        m.slab("screen",(0,-10.79,-.025),(30.58,18.78,.049),.46)
        m.disk("mist",(0,-20.56,-.022),.118,.038)
        m.anchor("screen",(0,-10.79,-.051))
    m.anchor("hinge",(0,10.47,1.715))
    m.anchor("base",(0,0,.02))


@tech("Laptop open","computer office keyboard screen monitor",29,31)
def laptop(m):
    notebook(m,True)


@tech("Laptop closed","computer notebook silver shut",39,-27)
def laptop_closed(m):
    notebook(m,False)


@tech("Keyboard","computer office typing workstation",49,-16)
def keyboard(m):
    m.slab("iron",(0,0,.84),(36.1,13.91,1.68),.89)
    with m.at((-3.62,0,1.68)):
        keys(m,1.96)
    for i in range(3):
        for j in range(5):
            m.box("smoke",(12.38+i*1.97,3.92-j*1.96,1.84),(1.78,1.79,.39),.114,2)
    m.anchor("home",(-3.62,0,2.03))


@tech("Wireless mouse","computer pointer workstation",41,143)
def mouse(m):
    with m.at(scale=(1,1.655,1)):
        m.lathe("graphite",[(0,2.58),(.23,2.93),(1.26,3.12),(1.49,3.1)])
        m.lathe("pewter",[(1.45,3.11),(1.78,3.18),(2.23,3.12),(2.92,2.76),
                         (3.43,2.09),(3.79,1.19),(3.92,.64),(3.98,.12)])
    m.tube("black",[(0,.22,4.01),(0,1.89,3.84),(0,3.42,3.46),
                    (0,4.52,2.95),(0,5.13,2.24),(0,5.25,1.75)],.067)
    m.disk("rubber",(0,1.98,3.56),.76,.68,(0,90,0),n=24)
    m.disk("teal",(0,1.98,3.56),.765,.19,(0,90,0),n=24)
    m.anchor("grip",(0,-.46,2.21))


@tech("Office monitor","computer display desktop screen workplace",17,25)
def monitor(m):
    m.slab("iron",(0,0,.68),(27.3,20.2,1.36),1.67)
    m.box("graphite",(0,3.05,12.72),(6.64,4,23.68),1.1)
    m.box("graphite",(0,.66,25.69),(53.9,4.04,32.9),1.58,5)
    m.slab("black",(0,-1.34,25.72),(53.52,32.42,.83),1.08,(90,0,0))
    m.slab("screen",(0,-1.76,26),(51.74,29.76,.21),.38,(90,0,0))
    m.disk("sky",(24.19,-1.79,10.44),.132,.085,(90,0,0))
    m.anchor("screen",(0,-1.865,26))


@tech("Telephone handset","landline phone receiver cordless earpiece",34,33)
def handset(m):
    for sign in (-1,1):
        with m.at((0,sign*7.79,0)):
            m.lathe("oxblood",[(0,2.6),(.31,2.87),(1.31,2.86),(1.68,2.52),
                              (3.22,2.21),(4.2,1.34),(4.31,1.2)])
            m.disk("black",(0,0,.024),1.88,.048)
    m.box("oxblood",(0,0,3.422),(3.63,16.99,2.07),.95,6)
    m.slab("plum",(0,0,4.43),(2.13,11.96,.063),.84)
    m.anchor("grip",(0,0,3.58))
    m.anchor("ear",(0,7.79,0))
    m.anchor("dock",(0,0,0))


@tech("Telephone base","landline office hotel phone keypad cradle",38,27)
def phone_base(m):
    m.box("rubber",(0,0,.66),(19.96,22.66,1.32),.64)
    m.box("oxblood",(0,0,3.13),(21.29,23.7,5.07),1.69,7)
    m.slab("plum",(-5.71,0,5.64),(7.24,22.31,.37),1.26)
    m.surface("dock",(-5.71,0,5.825),5.92,21.48)
    m.anchor("dock",(-5.71,0,5.825))
    for x in (-9.13,-2.29):
        for y in (-3.69,3.69):
            m.box("oxblood",(x,y,6.18),(.78,2.26,1.76),.373)
    m.slab("brass",(3.76,6.79,5.71),(10.17,4.4,.37),.47)
    m.slab("paper",(3.76,6.79,5.91),(9.29,3.6,.28),.38)
    for i in range(3):
        for j in range(4):
            m.box("cream" if j<3 else "brass",(.41+3.36*i,2.12-3.05*j,5.86),
                  (2.77,2.45,1.21),.47,4)
    m.anchor("keypad",(3.76,-2.45,6.47))


@tech("Remote control","television TV electronics buttons",43,30)
def remote(m):
    m.box("graphite",(0,0,1.03),(4.68,17.57,2.06),.91,5)
    m.disk("coral",(-1.16,7.01,2.03),.575,.47)
    for i in range(3):
        for j in range(3):
            m.box("smoke",(-1.28+1.28*i,5.27-j*1.28,2.1),(1.03,.94,.38),.17)
    m.disk("iron",(0,-.26,2.06),1.786,.4)
    m.disk("teal",(0,-.26,2.29),.846,.22)
    for i in (-1,1):
        m.box("black",(1.04*i,-4.51,2.04),(1.22,3.83,.51),.246)
        for j in (-1,1):
            m.box("cream",(1.04*i,-4.51+j,2.298),(.691,.086,.04))
        m.box("cream",(1.04*i,-3.51,2.298),(.086,.691,.04))
    m.anchor("grip",(0,-3.71,1.09))


@tech("USB drive","flash drive memory stick storage evidence",43,-31)
def usb_drive(m):
    m.slab("graphite",(0,-.59,.44),(1.96,4.51,.88),.41)
    m.slab("coral",(0,-.59,.887),(1.67,4.21,.092),.33)
    m.disk("sky",(0,.92,.94),.127,.047)
    m.box("steel",(0,2.19,.44),(1.21,1.24,.48),.058)
    for s in (-1,1):
        m.box("black",(s*.31,2.31,.679),(.226,.317,.053))
    m.box("ink",(0,2.81,.44),(1.067,.07,.356),.034)
    m.hoop("steel",(0,-3.42,.39),.789,.107)
    m.anchor("grip",(0,-1.61,.43))
    m.anchor("plug",(0,2.81,.44))


@tech("Rangefinder camera","photograph film camera lens evidence",21,30)
def camera(m):
    m.box("pewter",(0,0,4.19),(13.68,4.69,8.38),.71,6)
    m.box("black",(0,0,3.76),(13.81,4.82,5.84),.67,6)
    m.slab("screen",(4.15,-2.375,7.43),(2.48,1.18,.369),.286,(90,0,0))
    m.slab("cream",(-3.69,-2.375,7.43),(3.04,1.07,.37),.214,(90,0,0))
    for x in (-4.87,4.87):
        m.disk("iron",(x,0,8.5),1.34,.91,n=20)
        m.disk("chrome",(x,0,9),.918,.18)
    m.disk("wax",(-5.334,-2.43,5.13),.52,.28,(90,0,0))
    with m.at((0,-2.31,3.77),(90,0,0)):
        m.disk("chrome",(0,0,.26),3.481,.77,n=56)
        m.disk("graphite",(0,0,1.56),3.12,2.86,n=56)
        m.disk("iron",(0,0,2.31),3.19,.86,n=56)
        m.disk("black",(0,0,3.36),3.21,.82,n=56)
        m.disk("screen",(0,0,3.782),2.61,.077,n=56)
        m.hoop("chrome",(0,0,3.77),2.846,.122,segments=56)
        m.ball("screen",(0,0,3.81),(1.81,1.81,.272))
        m.anchor("lens",(0,0,4.12))
    m.anchor("grip",(-5.32,0,3.41))
    m.anchor("shutter",(-4.87,0,9.09))


@tech("Flashlight","battery light torch handheld search",34,28)
def flashlight(m):
    m.lathe("graphite",[(0,1.78),(.19,1.96),(1.3,1.96),(1.52,1.67),(10.73,1.67),
                        (11.27,1.98),(11.98,2.04),(13.81,2.89),(16.91,2.89),
                        (16.91,2.49),(15.24,2.36)])
    m.disk("chrome",(0,0,16.75),2.491,.205)
    m.disk("cream",(0,0,16.85),.81,.084)
    for z in (1,10.77,11.62,14.36,15.19,16.28):
        m.hoop("iron",(0,0,z),2.91 if z>14 else 1.96,.134)
    for i in range(8):
        m.disk("rubber",(0,0,2.16+i*.856),1.789,.5)
    m.box("amber",(0,-1.86,9.89),(1.02,.689,1.59),.29)
    m.anchor("grip",(0,0,6.19))
    m.anchor("light",(0,0,16.98))
