"""Pocket props and paired states that can recur across episodes."""
from math import cos, sin, pi, tau
from registry import category

things = category("Keepsakes")


def key_blade(m):
    m.hoop("brass",(0,0,0),1.02,.235)
    m.hoop("gold",(0,0,0),.77,.094)
    m.box("brass",(0,-1.1,0),(1.45,.68,.38),.15)
    m.box("gold",(0,-1.5,0),(.87,.19,.46),.09)
    m.prism("brass",[(-.38,-4.32),(-.22,-4.62),(.18,-4.62),(.44,-4.32),(.18,-4.06),
                     (.41,-3.86),(.14,-3.54),(.38,-3.36),(.19,-3.07),(.46,-2.74),
                     (.46,-1.32),(-.38,-1.32)],0,.238)
    m.box("bronze",(-.19,-2.92,.135),(.08,2.68,.036),.012)


@things("Brass key","door key hardware lock",56,-38)
def key(m):
    with m.at(rotate=(2.041,0,0)):
        key_blade(m)
    m.anchor("grip",(0,0,0))


@things("Hotel key and fob","door key hotel scarlet tag",56,-20)
def hotel_key(m):
    m.hoop("steel",(0,1.95,.24),1.36,.115)
    with m.at((-.42,0,.08),(0,0,-26)):
        key_blade(m)
    with m.at((.36,1.57,0),(0,0,23)):
        m.slab("oxblood",(0,-3.81,0),(4.96,6.5,.36),.81)
        m.slab("wax",(0,-3.81,.188),(4.65,6.19,.12),.66)
        m.disk("brass",(0,-1.18,.32),.44,.14)
        m.hoop("gold",(0,-3.97,.259),1.34,.055)
        with m.at((0,-3.97,.269),(0,0,45)):
            m.box("gold",(0,0,0),(1.05,1.05,.049),.02)
    m.anchor("grip",(0,2.98,.24))


@things("Room card","keycard hotel access pass plastic",57,-28)
def keycard(m):
    m.slab("forest",(0,0,.082),(8.56,5.4,.164),.32)
    m.slab("gold",(0,1.78,.181),(8.54,.33,.038),.14)
    m.slab("brass",(-2.37,-.08,.189),(1.5,1.14,.067),.22)
    for dy in (-.19,.19):
        m.box("bronze",(-2.37,dy-.08,.23),(1.54,.035,.019))
    with m.at((2.15,-.51,.18),(0,0,45)):
        for dx in (-.65,0,.65):
            m.box("gold",(dx,0,.01),(.29,1.6,.028))
    m.anchor("grip",(-3.25,0,.06))


@things("Lucky coin","change brass coin token",51,16)
def coin(m):
    m.disk("brass",(0,0,.12),1.29,.21,n=64)
    for i in range(48):
        a = tau*i/48
        m.disk("gold",(1.277*cos(a),1.277*sin(a),.115),.036,.19,n=8)
    m.hoop("gold",(0,0,.217),1.204,.075)
    m.hoop("gold",(0,0,.234),.964,.024)
    star = []
    for i in range(16):
        r = .855 if i%2==0 else .37
        star.append((r*cos(i*pi/8),r*sin(i*pi/8)))
    m.prism("gold",star,.259,.079)
    m.anchor("grip",(0,0,.12))


@things("Wedding band","ring jewelry gold marriage",39)
def band(m):
    m.lathe("gold",[(0,1.015),(.055,1.115),(.27,1.151),(.47,1.114),(.53,1.015),
                    (.51,.968),(.07,.968)],56,loop=True)
    m.hoop("brass",(0,0,.28),1.151,.019,segments=56)
    m.anchor("grip",(0,1.05,.24))


def diamond(m):
    m.hoop("gold",(0,0,0),.99,.127,(90,0,0),48)
    for sign in (-1,1):
        m.rod("gold",(sign*.64,0,.75),(sign*.23,0,1.07),.081)
    with m.at((0,0,.97)):
        m.lathe("steel",[(0,.17),(.115,.266),(.21,.231)],16)
        m.lathe("gem",[(.12,.04),(.336,.42),(.388,.42),(.572,.264)],10,smooth=False)
        for i in range(6):
            x,y = cos(tau*i/6),sin(tau*i/6)
            m.rod("gold",(.191*x,.191*y,.065),(.414*x,.414*y,.396),.04,8)


@things("Solitaire ring","diamond engagement wedding jewelry",47,-25)
def engagement_ring(m):
    # The gem projects past the band. Settle both on the table.
    with m.at(rotate=(-83.23,0,0)):
        diamond(m)
        m.anchor("grip",(0,0,-.97))


def jewel_case(m,opened):
    m.box("forest",(0,0,1.35),(6.6,6.46,2.7),.69,6)
    m.slab("brass",(0,0,2.52),(6.62,6.48,.26),.51)
    m.slab("velvet",(0,0,2.682),(6.31,6.18,.12),.45)
    for side in (-1,1):
        m.box("forest",(0,side*1.49,2.715),(6.2,2.89,.69),.33)
    m.rod("brass",(-1.75,3.16,2.71),(1.75,3.16,2.71),.25)
    with m.at((0,3.16,2.75),(-104 if opened else 0,0,0)):
        m.box("forest",(0,-3.16,1.18),(6.6,6.45,2.42),.73,6)
        m.slab("gold",(0,-3.16,.19),(6.54,6.44,.19),.59)
        m.slab("flax",(0,-3.16,.05),(5.82,5.81,.25),.54)
        m.hoop("brass",(0,-3.16,2.42),1.27,.055)
    m.box("brass",(0,-3.28,2.44),(1.1,.19,.45),.09)
    if opened:
        with m.at((0,0,3.38)):
            diamond(m)
    m.anchor("grip",(0,0,1.82))
    m.anchor("hinge",(0,3.16,2.71))
    m.anchor("base",(0,0,0))


@things("Ring case closed","jewelry box velvet proposal shut",28,26)
def ring_box(m):
    jewel_case(m,False)


@things("Ring case open","jewelry box engagement proposal reveal",23,20)
def open_ring_box(m):
    jewel_case(m,True)


@things("Oval locket","necklace gold charm pendant chain",59,15)
def pendant(m):
    points = [(4.58*sin(tau*j/100),4.65-5.4*cos(tau*j/100),.057) for j in range(100)]
    m.tube("gold",points,.057,8,True)
    m.hoop("brass",(0,-.96,.085),.34,.085)
    m.ball("brass",(0,-3,.26),(1.36,1.76,.26))
    m.ball("gold",(0,-3,.48),(1.14,1.55,.21))
    m.ball("teal",(0,-3,.6),(.555,.886,.303))
    m.anchor("grip",(0,10,.057))


def watch_face(m,r,light=False):
    m.disk("brass",(0,0,0),r,.35*r,n=48)
    m.disk("paper" if light else "ink",(0,0,.18*r),.905*r,.07*r,n=48)
    m.hoop("gold",(0,0,.2*r),.925*r,.049*r,segments=48)
    for i in range(12):
        with m.at(rotate=(0,0,30*i)):
            m.box("brass",(0,.75*r,.225*r),(.055*r,.148*r,.03*r))
    for i,(angle,l) in enumerate(((56,.558),(-63,.81),(208,.84))):
        with m.at(rotate=(0,0,angle)):
            m.box("coral" if i==2 else ("ink" if light else "cream"),
                  (0,l*r*.397,(.27+.038*i)*r),((.021 if i==2 else .063)*r,1.2*l*r,.032*r))
    m.disk("gold",(0,0,.35*r),.074*r,.071*r)


@things("Leather wristwatch","watch time analog accessory",54,29)
def watch(m):
    m.slab("leather",(0,0,.24),(2.21,20,.45),.41)
    for k in (-.88,.88):
        m.rod("saddle",(k,-9.66,.436),(k,9.66,.436),.031)
    with m.at((0,0,.76)):
        watch_face(m,2.01)
    for i in range(5):
        m.disk("suede",(0,-8.56+.88*i,.47),.13,.046)
    for k in (-1,1):
        m.box("brass",(1.22*k,10.19,.43),(.28,1.98,.44),.12)
    m.box("brass",(0,11.04,.43),(2.58,.28,.44),.129)
    m.box("brass",(0,10.47,.509),(.22,1.54,.18),.08)
    m.disk("gold",(2.09,0,.76),.21,.22,(0,90,0))
    m.anchor("grip",(0,7.67,.25))


@things("Hospital bands","hospital baby wristbands bracelet medical twins",42,-25)
def bands(m):
    for sign,color in ((-1,"pink"),(1,"blue")):
        with m.at((sign*2.85,0,0)):
            m.lathe("porcelain",[(0,2.41),(1.38,2.41),(1.38,2.26),(.015,2.26)],48,loop=True)
            m.lathe(color,[(.31,2.43),(.74,2.43),(.74,2.406),(.32,2.406)],48,loop=True)
            m.box("paper",(0,-2.34,.73),(2.27,.43,1.21),.16)
            m.disk(color,(.7,-2.57,.7),.25,.15,(90,0,0))
    m.anchor("grip",(-2.85,2.38,.63))


@things("Car remote","car key fob lock vehicle",45,-27)
def car_fob(m):
    m.slab("iron",(0,0,.78),(3.89,6.91,1.56),1.72)
    m.slab("black",(0,0,1.56),(3.51,6.61,.31),1.56)
    for i,(z,color) in enumerate(((1.6,"smoke"),(-.06,"smoke"),(-1.72,"coral"))):
        m.slab(color,(0,z,1.81),(2.47,1.47,.24),.52)
        if i<2:
            m.hoop("cream",(.16*i,z+.19,1.939),.266,.051)
            if i:
                m.slab(color,(.41,z+.06,1.993),(.29,.16,.054),.04)
            m.box("cream",(0,z-.19,1.982),(.84,.53,.113),.054)
        else:
            m.prism("cream",[(-.39,z-.26),(.39,z-.26),(0,z+.37)],1.964,.091)
    m.hoop("steel",(0,-4.22,.86),1.33,.137)
    m.anchor("grip",(0,0,.81))
