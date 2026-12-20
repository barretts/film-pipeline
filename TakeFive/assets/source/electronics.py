"""Electronics. Handsets, bases and laptop states share registration points."""

from registry import category

tech = category("Electronics")


def phone(m):
    m.slab("graphite", (0, 0, 0.415), (7.42, 15.4, 0.83), 1.05)
    m.slab("pewter", (0, 0, 0.409), (7.46, 15.44, 0.62), 1.08)
    m.slab("black", (0, 0, 0.85), (7.37, 15.35, 0.076), 1.02)
    m.slab("screen", (0, 0, 0.894), (7.03, 15.01, 0.052), 0.87)
    m.slab("black", (0, 6.95, 0.93), (2.47, 0.58, 0.036), 0.29)
    m.disk("smoke", (0.81, 6.95, 0.95), 0.16, 0.02)
    for sign, y, length in ((-1, 2.13, 1.33), (-1, 3.87, 1.33), (1, 2.41, 2.28)):
        m.box("iron", (3.79 * sign, y, 0.4), (0.18, length, 0.21), 0.072)
    m.box("black", (0, -7.714, 0.4), (0.89, 0.062, 0.22), 0.031)
    for side in (-1, 1):
        for i in range(5):
            m.disk("black", (side * (1 + i * 0.325), -7.72, 0.404), 0.089, 0.033, (90, 0, 0), n=10)
    # Side rails keep the camera lenses clear of the table.
    m.slab("teal", (0, 0, -0.042), (7.29, 15.32, 0.176), 1.01)
    m.slab("iron", (1.28, 5.28, -0.136), (3.91, 3.89, 0.027), 0.77)
    for x, y in ((0.45, 6.12), (2.1, 6.12), (2.1, 4.47)):
        m.disk("steel", (x, y, -0.148), 0.737, 0.031)
        m.disk("black", (x, y, -0.165), 0.645, 0.019)
        m.disk("screen", (x, y, -0.176), 0.368, 0.014)
    m.disk("cream", (0.45, 4.47, -0.15), 0.31, 0.028)
    for x in (-3.14, 3.14):
        m.slab("rubber", (x, 0, -0.145), (0.24, 13.65, 0.079), 0.11)
    m.anchor("grip", (0, -1.3, 0.4))
    m.anchor("screen", (0, 0, 0.92))


@tech("Mobile phone", "smartphone cell phone screen message", 52, -28)
def phone_up(m):
    phone(m)
    m.anchor("base", (0, 0, -0.1845))


@tech("Mobile phone face down", "smartphone cell phone teal camera", 52, 23)
def phone_down(m):
    with m.at(rotate=(0, 180, 0)):
        phone(m)
    m.anchor("base", (0, 0, -0.96))


@tech("Two way radio", "walkie talkie handset transceiver portable security", 16, 25)
def radio(m):
    m.box("graphite", (0, 0, 6.3), (5.85, 3.92, 12.6), 0.78, 5)
    m.slab("rubber", (0, 0, 0.51), (5.94, 4.04, 1.02), 0.83)
    m.box("rubber", (0, 1.87, 6.38), (3.91, 0.61, 10.73), 0.28)
    m.slab("rubber", (0, 0, 11.62), (6.01, 4.07, 1.38), 0.71)
    for i in range(6):
        m.box("black", (0, -1.96, 7.31 + i * 0.521), (4.62, 0.27, 0.295), 0.13)
    for i in range(4):
        m.box("rubber", (2.923, -0.14, 2.02 + i * 0.56), (0.137, 2.57, 0.35), 0.063)
    m.box("black", (0, -1.95, 5.46), (4.52, 0.33, 2.25), 0.16)
    m.box("mist", (0, -2.12, 5.46), (4.12, 0.065, 1.85), 0.03)
    for i in range(4):
        m.box("ink", (-1.56 + 0.31 * i, -2.16, 5.04 + 0.13 * i), (0.18, 0.043, 0.32 + 0.26 * i))
    for i, color in enumerate(("coral", "smoke", "teal")):
        m.box(color, (-1.45 + 1.45 * i, -2, 3.22), (1.23, 0.39, 0.98), 0.18)
    m.box("coral", (-2.95, 0, 8.57), (0.43, 1.78, 3.38), 0.2)
    with m.at((-1.69, 0.19, 12.52)):
        m.lathe("rubber", [(0, 0.799), (0.98, 0.797), (1.44, 0.54), (8.03, 0.304), (8.12, 0.235)])
    for x in (0.38, 1.95):
        m.disk("black", (x, 0.22, 13.17), 0.675, 1.38, n=16)
        m.disk("amber", (x, 0.22, 13.89), 0.47, 0.09)
    m.anchor("grip", (0, 0, 5.86))
    m.anchor("dock", (0, 0, 0))


@tech("Radio charging dock", "walkie talkie base cradle charger security", 36, 29)
def radio_dock(m):
    m.box("rubber", (0, 0, 0.64), (9.17, 7.47, 1.28), 0.57)
    m.slab("graphite", (0, 0, 1.27), (9.48, 7.74, 1.77), 0.97)
    for s in (-1, 1):
        m.box("iron", (3.89 * s, 0, 2.85), (1.33, 5.46, 2.23), 0.29)
    m.box("iron", (0, 3, 3.48), (8.63, 1.25, 4.4), 0.44)
    m.box("iron", (0, -3.04, 2.32), (8.63, 1.22, 1.37), 0.41)
    m.box("teal", (0, -3.88, 1.35), (2.4, 0.085, 0.3), 0.041)
    m.surface("dock", (0, 0, 2.155), 6.4, 4.56)
    m.anchor("dock", (0, 0, 2.155))


def knob(m, x, z, r):
    m.disk("black", (x, 0, z), r * 1.16, 0.59, (90, 0, 0))
    m.disk("pewter", (x, -0.65, z), r, 1.47, (90, 0, 0))
    m.disk("iron", (x, -1.41, z), 0.88 * r, 0.12, (90, 0, 0))
    m.box("cream", (x, -1.5, z + 0.61 * r), (0.11 * r, 0.066, 0.5 * r))


@tech("Shortwave receiver", "radio desk transceiver tuner dial broadcast", 21, 29)
def receiver(m):
    for x in (-12, 12):
        for y in (-8, 8):
            m.disk("rubber", (x, y, 0.58), 1.26, 1.16)
    m.box("graphite", (0, 0, 6.26), (31.5, 21, 10.7), 0.67)
    for x in (-15.74, 15.74):
        m.box("walnut", (x, 0, 6.2), (1.69, 21.45, 11.1), 0.4)
    for i in range(13):
        m.box("black", (5 + 0.55 * i, -0.96, 11.6), (0.33, 9.47, 0.11), 0.05)
    with m.at((0, -10.51, 0)):
        m.box("iron", (0, 0, 6.32), (29.8, 0.69, 9.89), 0.32)
        m.box("black", (-4.92, -0.39, 7.4), (17.06, 0.41, 5.25), 0.2)
        m.box("amber", (-4.92, -0.61, 7.4), (16.36, 0.07, 4.46))
        for i in range(31):
            m.box("ink", (-12.42 + i * 0.5, -0.656, 8.4), (0.101, 0.033, 1.46 if i % 5 == 0 else 0.64))
        m.box("wax", (-6.5, -0.69, 7.45), (0.17, 0.065, 4.28))
        m.box("ink", (-4.92, -0.65, 6.36), (15.55, 0.039, 0.117))
        for i in range(8):
            m.box("cream" if i < 6 else "coral", (-12.39 + i * 2.02, -0.72, 3.44), (1.72, 1.05, 1.22), 0.125)
        with m.at((0, -0.38, 0)):
            knob(m, 9.86, 6.43, 3.25)
            knob(m, 4.94, 3.68, 1.031)
    m.anchor("tune", (9.86, -12.3, 6.43))


@tech("Broadcast microphone", "retro radio studio microphone mic stand", 17, 21)
def microphone(m):
    m.lathe("graphite", [(0, 7.12), (0.4, 7.53), (1.61, 7.04), (2.25, 3.44), (2.45, 2.18)])
    m.disk("brass", (0, 0, 2.56), 1.91, 0.75)
    m.disk("pewter", (0, 0, 7.39), 1.04, 9.51)
    m.tube(
        "chrome",
        [
            (-5.44, 0, 20.5),
            (-5.44, 0, 13.3),
            (-5.01, 0, 12.51),
            (-4.18, 0, 12.1),
            (4.18, 0, 12.1),
            (5.01, 0, 12.51),
            (5.44, 0, 13.3),
            (5.44, 0, 20.5),
        ],
        0.53,
    )
    for s in (-1, 1):
        m.disk("brass", (s * 5.26, 0, 20.6), 1.27, 2.39, (0, 90, 0))
    with m.at((0, 0, 20.6), (-11, 0, 0)):
        m.box("pewter", (0, 0, 0), (8.8, 6.83, 13.7), 3.24, 8)
        for s in (-1, 1):
            m.box("black", (0, s * 2.87, 0), (7.84, 1.32, 11.54), 0.653, 5)
            for i in range(-5, 6):
                m.box("chrome", (0, s * 3.55, i * 0.96), (7.37, 0.54, 0.48), 0.217)
            m.box("steel", (0, s * 3.78, 0), (0.85, 0.41, 10.2), 0.193)
        m.disk("brass", (0, -3.97, -0.37), 1.08, 0.35, (90, 0, 0))
        m.anchor("capsule", (0, -3.54, 0))


def keys(m, pitch):
    for row in range(5):
        y = pitch * (2 - row)
        for i in range(14):
            if row == 4 and 4 <= i <= 9:
                continue
            m.box("graphite", ((i - 6.5) * pitch, y, 0.158), (pitch - 0.156, pitch - 0.169, 0.395), 0.114, 2)
    m.box("graphite", (0, -2 * pitch, 0.158), (6 * pitch - 0.156, pitch - 0.169, 0.395), 0.114, 2)


def notebook(m, opened):
    m.slab("pewter", (0, 0, 0.64), (32, 21.36, 1.24), 1)
    m.slab("steel", (0, 0, 1.227), (31.88, 21.2, 0.132), 0.96)
    with m.at((0, 3.56, 1.29)):
        keys(m, 2)
    m.slab("pewter", (0, -6.34, 1.311), (12.91, 6.86, 0.064), 0.4)
    for x in (-11, 11):
        m.rod("iron", (x - 2.33, 10.21, 1.68), (x + 2.33, 10.21, 1.68), 0.565)
    with m.at((0, 10.47, 1.715), (-106 if opened else 0, 0, 0)):
        m.slab("pewter", (0, -10.48, 0.38), (32, 21.36, 0.68), 1.06)
        m.slab("black", (0, -10.48, 0.049), (31.79, 21.16, 0.136), 0.93)
        m.slab("screen", (0, -10.79, -0.025), (30.58, 18.78, 0.049), 0.46)
        m.disk("mist", (0, -20.56, -0.022), 0.118, 0.038)
        m.anchor("screen", (0, -10.79, -0.051))
    m.anchor("hinge", (0, 10.47, 1.715))
    m.anchor("base", (0, 0, 0.02))


@tech("Laptop open", "computer office keyboard screen monitor", 29, 31)
def laptop(m):
    notebook(m, True)


@tech("Laptop closed", "computer notebook silver shut", 39, -27)
def laptop_closed(m):
    notebook(m, False)


@tech("Keyboard", "computer office typing workstation", 49, -16)
def keyboard(m):
    m.slab("iron", (0, 0, 0.84), (36.1, 13.91, 1.68), 0.89)
    with m.at((-3.62, 0, 1.68)):
        keys(m, 1.96)
    for i in range(3):
        for j in range(5):
            m.box("smoke", (12.38 + i * 1.97, 3.92 - j * 1.96, 1.84), (1.78, 1.79, 0.39), 0.114, 2)
    m.anchor("home", (-3.62, 0, 2.03))


@tech("Wireless mouse", "computer pointer workstation", 41, 143)
def mouse(m):
    with m.at(scale=(1, 1.655, 1)):
        m.lathe("graphite", [(0, 2.58), (0.23, 2.93), (1.26, 3.12), (1.49, 3.1)])
        m.lathe(
            "pewter",
            [
                (1.45, 3.11),
                (1.78, 3.18),
                (2.23, 3.12),
                (2.92, 2.76),
                (3.43, 2.09),
                (3.79, 1.19),
                (3.92, 0.64),
                (3.98, 0.12),
            ],
        )
    m.tube(
        "black",
        [(0, 0.22, 4.01), (0, 1.89, 3.84), (0, 3.42, 3.46), (0, 4.52, 2.95), (0, 5.13, 2.24), (0, 5.25, 1.75)],
        0.067,
    )
    m.disk("rubber", (0, 1.98, 3.56), 0.76, 0.68, (0, 90, 0), n=24)
    m.disk("teal", (0, 1.98, 3.56), 0.765, 0.19, (0, 90, 0), n=24)
    m.anchor("grip", (0, -0.46, 2.21))


@tech("Office monitor", "computer display desktop screen workplace", 17, 25)
def monitor(m):
    m.slab("iron", (0, 0, 0.68), (27.3, 20.2, 1.36), 1.67)
    m.box("graphite", (0, 3.05, 12.72), (6.64, 4, 23.68), 1.1)
    m.box("graphite", (0, 0.66, 25.69), (53.9, 4.04, 32.9), 1.58, 5)
    m.slab("black", (0, -1.34, 25.72), (53.52, 32.42, 0.83), 1.08, (90, 0, 0))
    m.slab("screen", (0, -1.76, 26), (51.74, 29.76, 0.21), 0.38, (90, 0, 0))
    m.disk("sky", (24.19, -1.79, 10.44), 0.132, 0.085, (90, 0, 0))
    m.anchor("screen", (0, -1.865, 26))


@tech("Telephone handset", "landline phone receiver cordless earpiece", 34, 33)
def handset(m):
    for sign in (-1, 1):
        with m.at((0, sign * 7.79, 0)):
            m.lathe(
                "oxblood",
                [(0, 2.6), (0.31, 2.87), (1.31, 2.86), (1.68, 2.52), (3.22, 2.21), (4.2, 1.34), (4.31, 1.2)],
            )
            m.disk("black", (0, 0, 0.024), 1.88, 0.048)
    m.box("oxblood", (0, 0, 3.422), (3.63, 16.99, 2.07), 0.95, 6)
    m.slab("plum", (0, 0, 4.43), (2.13, 11.96, 0.063), 0.84)
    m.anchor("grip", (0, 0, 3.58))
    m.anchor("ear", (0, 7.79, 0))
    m.anchor("dock", (0, 0, 0))


@tech("Telephone base", "landline office hotel phone keypad cradle", 38, 27)
def phone_base(m):
    m.box("rubber", (0, 0, 0.66), (19.96, 22.66, 1.32), 0.64)
    m.box("oxblood", (0, 0, 3.13), (21.29, 23.7, 5.07), 1.69, 7)
    m.slab("plum", (-5.71, 0, 5.64), (7.24, 22.31, 0.37), 1.26)
    m.surface("dock", (-5.71, 0, 5.825), 5.92, 21.48)
    m.anchor("dock", (-5.71, 0, 5.825))
    for x in (-9.13, -2.29):
        for y in (-3.69, 3.69):
            m.box("oxblood", (x, y, 6.18), (0.78, 2.26, 1.76), 0.373)
    m.slab("brass", (3.76, 6.79, 5.71), (10.17, 4.4, 0.37), 0.47)
    m.slab("paper", (3.76, 6.79, 5.91), (9.29, 3.6, 0.28), 0.38)
    for i in range(3):
        for j in range(4):
            m.box(
                "cream" if j < 3 else "brass",
                (0.41 + 3.36 * i, 2.12 - 3.05 * j, 5.86),
                (2.77, 2.45, 1.21),
                0.47,
                4,
            )
    m.anchor("keypad", (3.76, -2.45, 6.47))


@tech("Remote control", "television TV electronics buttons", 43, 30)
def remote(m):
    m.box("graphite", (0, 0, 1.03), (4.68, 17.57, 2.06), 0.91, 5)
    m.disk("coral", (-1.16, 7.01, 2.03), 0.575, 0.47)
    for i in range(3):
        for j in range(3):
            m.box("smoke", (-1.28 + 1.28 * i, 5.27 - j * 1.28, 2.1), (1.03, 0.94, 0.38), 0.17)
    m.disk("iron", (0, -0.26, 2.06), 1.786, 0.4)
    m.disk("teal", (0, -0.26, 2.29), 0.846, 0.22)
    for i in (-1, 1):
        m.box("black", (1.04 * i, -4.51, 2.04), (1.22, 3.83, 0.51), 0.246)
        for j in (-1, 1):
            m.box("cream", (1.04 * i, -4.51 + j, 2.298), (0.691, 0.086, 0.04))
        m.box("cream", (1.04 * i, -3.51, 2.298), (0.086, 0.691, 0.04))
    m.anchor("grip", (0, -3.71, 1.09))


@tech("USB drive", "flash drive memory stick storage evidence", 43, -31)
def usb_drive(m):
    m.slab("graphite", (0, -0.59, 0.44), (1.96, 4.51, 0.88), 0.41)
    m.slab("coral", (0, -0.59, 0.887), (1.67, 4.21, 0.092), 0.33)
    m.disk("sky", (0, 0.92, 0.94), 0.127, 0.047)
    m.box("steel", (0, 2.19, 0.44), (1.21, 1.24, 0.48), 0.058)
    for s in (-1, 1):
        m.box("black", (s * 0.31, 2.31, 0.679), (0.226, 0.317, 0.053))
    m.box("ink", (0, 2.81, 0.44), (1.067, 0.07, 0.356), 0.034)
    m.hoop("steel", (0, -3.42, 0.39), 0.789, 0.107)
    m.anchor("grip", (0, -1.61, 0.43))
    m.anchor("plug", (0, 2.81, 0.44))


@tech("Rangefinder camera", "photograph film camera lens evidence", 21, 30)
def camera(m):
    m.box("pewter", (0, 0, 4.19), (13.68, 4.69, 8.38), 0.71, 6)
    m.box("black", (0, 0, 3.76), (13.81, 4.82, 5.84), 0.67, 6)
    m.slab("screen", (4.15, -2.375, 7.43), (2.48, 1.18, 0.369), 0.286, (90, 0, 0))
    m.slab("cream", (-3.69, -2.375, 7.43), (3.04, 1.07, 0.37), 0.214, (90, 0, 0))
    for x in (-4.87, 4.87):
        m.disk("iron", (x, 0, 8.5), 1.34, 0.91, n=20)
        m.disk("chrome", (x, 0, 9), 0.918, 0.18)
    m.disk("wax", (-5.334, -2.43, 5.13), 0.52, 0.28, (90, 0, 0))
    with m.at((0, -2.31, 3.77), (90, 0, 0)):
        m.disk("chrome", (0, 0, 0.26), 3.481, 0.77, n=56)
        m.disk("graphite", (0, 0, 1.56), 3.12, 2.86, n=56)
        m.disk("iron", (0, 0, 2.31), 3.19, 0.86, n=56)
        m.disk("black", (0, 0, 3.36), 3.21, 0.82, n=56)
        m.disk("screen", (0, 0, 3.782), 2.61, 0.077, n=56)
        m.hoop("chrome", (0, 0, 3.77), 2.846, 0.122, segments=56)
        m.ball("screen", (0, 0, 3.81), (1.81, 1.81, 0.272))
        m.anchor("lens", (0, 0, 4.12))
    m.anchor("grip", (-5.32, 0, 3.41))
    m.anchor("shutter", (-4.87, 0, 9.09))


@tech("Flashlight", "battery light torch handheld search", 34, 28)
def flashlight(m):
    m.lathe(
        "graphite",
        [
            (0, 1.78),
            (0.19, 1.96),
            (1.3, 1.96),
            (1.52, 1.67),
            (10.73, 1.67),
            (11.27, 1.98),
            (11.98, 2.04),
            (13.81, 2.89),
            (16.91, 2.89),
            (16.91, 2.49),
            (15.24, 2.36),
        ],
    )
    m.disk("chrome", (0, 0, 16.75), 2.491, 0.205)
    m.disk("cream", (0, 0, 16.85), 0.81, 0.084)
    for z in (1, 10.77, 11.62, 14.36, 15.19, 16.28):
        m.hoop("iron", (0, 0, z), 2.91 if z > 14 else 1.96, 0.134)
    for i in range(8):
        m.disk("rubber", (0, 0, 2.16 + i * 0.856), 1.789, 0.5)
    m.box("amber", (0, -1.86, 9.89), (1.02, 0.689, 1.59), 0.29)
    m.anchor("grip", (0, 0, 6.19))
    m.anchor("light", (0, 0, 16.98))
