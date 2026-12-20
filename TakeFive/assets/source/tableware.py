"""Small props for kitchens, restaurants and a hotel bar."""
from math import cos, sin, pi, tau

from registry import category

table = category("Tableware")


def cup_handle(m, color, x, z, h, width, wire):
    m.tube(color,[(x+width*sin(pi*i/24),0,z+h*cos(pi*i/24)) for i in range(25)],wire,16)
    m.anchor("grip",(x+width,0,z))


@table("Diner mug","cup coffee ceramic handle kitchen",32)
def mug(m):
    m.lathe("teal",[(0,3.1),(.28,3.27),(.45,3.3),(.52,3.68),(1,3.98),
                    (2,4.04),(9,4.16),(9.4,4.05),(9.4,3.7),(1.05,3.57),(.92,3.25)])
    m.hoop("cream",(0,0,9.33),3.9,.19)
    m.hoop("cream",(0,0,1.23),3.995,.077)
    m.hoop("cream",(0,0,1.58),4.025,.036)
    cup_handle(m,"teal",3.94,4.85,2.87,3.25,.59)


@table("Tea and saucer","cup china drink cafe porcelain",32)
def teacup(m):
    m.lathe("porcelain",[(0,3.7),(.22,4),(.55,6.6),(1.15,7.25),(1.27,7.22),(.6,5.0),(.45,3.15)])
    m.hoop("brass",(0,0,1.23),7.22,.065)
    m.lathe("porcelain",[(.45,2.45),(.96,2.52),(1.18,2.88),(2,3.82),(4,4.56),
                         (6.4,4.96),(6.45,4.72),(3.1,4.06),(1.65,2.78)])
    m.hoop("brass",(0,0,6.42),4.86,.095)
    m.disk("espresso",(0,0,5.96),4.64,.08)
    cup_handle(m,"porcelain",4.21,4.32,1.61,2.44,.35)


@table("Takeaway coffee","cup lid sleeve cafe travel",20)
def takeaway(m):
    m.lathe("paper",[(0,3),(.35,3.08),(12.3,4.48),(12.5,4.5)])
    m.lathe("kraft",[(3,3.53),(8.8,4.24)])
    m.lathe("ink",[(12.32,4.72),(12.98,4.67),(13.12,4.37),(13.63,4.13),(13.68,3.9),(13.24,3.68)])
    m.hoop("slate",(0,0,12.45),4.66,.085)
    m.ball("black",(0,-3.98,13.65),(.64,.14,.044))
    # Printed emblem on the sleeve.
    m.disk("forest",(0,-3.895,5.91),1.68,.09,(97,0,0))
    for dx in (-.26,.26):
        m.ball("cream",(dx,-3.99,5.91),(.21,.14,.72),(-5,17,0))
    m.anchor("grip",(0,0,5.8))


@table("Mineral water","bottle glass cap drink water",19)
def water_bottle(m):
    m.lathe("glass",[(0,3.18),(.45,3.5),(15,3.5),(16,3.3),(18.35,1.65),(19.1,1.4),
                     (21,1.4),(21,1.15),(18.7,1.15),(15.2,3.23),(.75,3.23)])
    for z in (.8,1.28,1.76,14.75):
        m.hoop("glass",(0,0,z),3.49,.085)
    m.disk("paper",(0,0,9.4),3.55,7.25)
    for z in (6,6.25,12.64):
        m.disk("teal",(0,0,z),3.57,.12)
    m.disk("teal",(0,-3.57,9.55),1.32,.04,(90,0,0))
    m.ball("sky",(0,-3.62,9.65),(.53,.065,.82))
    m.disk("teal",(0,0,21.4),1.58,1.68)
    m.hoop("sky",(0,0,20.88),1.59,.075)
    m.anchor("grip",(0,0,11))


@table("Vintage wine","bottle wine bar cork label",15)
def wine_bottle(m):
    m.lathe("green glass",[(0,3.48),(.55,3.84),(18.45,3.85),(19.5,3.67),(20.67,2.96),
                           (21.5,1.84),(22.3,1.28),(29.4,1.28),(29.4,1.09),(21.8,1.09),(18.45,3.58),(.89,3.57)])
    m.disk("paper",(0,0,10.57),3.88,9.22)
    for z in (6.5,14.65):
        m.disk("bronze",(0,0,z),3.91,.08)
    m.disk("wax",(0,-3.83,11.13),1.5,.2,(90,0,0))
    m.hoop("gold",(0,-3.96,11.13),1.17,.065,(90,0,0))
    m.disk("oxblood",(0,0,27.03),1.34,6.55)
    m.disk("oxblood",(0,0,29.32),1.56,1.18)
    m.hoop("gold",(0,0,24.36),1.36,.076)
    m.anchor("grip",(0,0,22))


@table("Stemmed wine glass","goblet drink bar glass",20)
def wine_glass(m):
    m.lathe("glass",[(0,3.52),(.11,3.75),(.24,3.64),(.41,1.5),(.7,.74),(1.23,.41),
                     (8.5,.34),(9.4,.7),(9.84,1.23),(10.7,2.85),(12.17,3.93),(13.6,4.33),
                     (15.4,4.32),(20.7,3.15),(20.7,3.03),(15.4,4.19),(13.6,4.19),(12.27,3.81),
                     (10.89,2.61),(10.35,1.26)],48)
    m.anchor("grip",(0,0,5.5))


@table("Low tumbler","water whiskey glass drink",36)
def tumbler(m):
    m.lathe("glass",[(0,3.46),(.17,3.76),(1.44,3.88),(9.2,4.16),(9.2,3.96),
                     (1.62,3.61),(1.28,3.38)],48)
    for i in range(16):
        a = tau*i/16
        m.rod("glass",(3.83*cos(a),3.83*sin(a),1.42),(4.04*cos(a),4.04*sin(a),6.62),.102)
    m.anchor("grip",(0,0,4.9))


@table("Stoneware bowl","ceramic kitchen breakfast dish",32)
def bowl(m):
    m.lathe("teal",[(0,4.7),(.67,4.79),(1.27,6.21),(3.7,8.06),(7.2,9.21),
                    (7.32,8.85),(3.77,7.6),(1.6,5.59),(1.03,4.28)])
    m.hoop("cream",(0,0,7.24),9.04,.16)
    m.hoop("cream",(0,0,5.84),8.77,.064)
    m.hoop("cream",(0,0,5.54),8.68,.043)
    m.anchor("grip",(9.05,0,7.15))


@table("Dinner plate","ceramic tray dish restaurant",41)
def plate(m):
    m.lathe("porcelain",[(0,7.3),(.35,7.6),(.45,9.23),(1.46,12.25),(1.8,12.65),
                         (2.06,12.54),(1.86,11.57),(1.12,9.21),(.92,8.47)],56)
    for r,z in [(12.47,2.05),(9.27,1.17)]:
        m.hoop("teal",(0,0,z),r,.07)
    m.surface("well",(0,0,.92),11.5,11.5)
    m.anchor("grip",(12,0,1.8))


@table("Porcelain teapot","ceramic tea kitchen kettle",24,22)
def teapot(m):
    m.lathe("cream",[(0,5.13),(.57,5.18),(1.54,6.39),(4.98,7.88),(7.43,8.09),
                     (9.12,7.87),(11.02,6.44),(12.19,4.71)])
    m.hoop("brass",(0,0,12.12),4.85,.17)
    m.lathe("teal",[(12.22,5.32),(12.68,5.21),(13.48,3.48),(13.86,1.1)])
    m.ball("brass",(0,0,14.49),(1.28,1.28,.99))
    cup_handle(m,"teal",6.31,6.95,4.21,6.66,.83)
    with m.at((-6,0,5),(0,-49,0)):
        m.lathe("cream",[(-1.2,2.95),(2,2.53),(5,1.65),(9.54,1.36),(10.22,1.6),
                         (10.27,1.26),(7.1,1.)])
        m.hoop("brass",(0,0,10.2),1.48,.105)
