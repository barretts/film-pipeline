"""Modular furniture. Usable rectangles leave clearance for edges, arms and trim."""

from registry import category

furniture = category("Furniture")


def legs(m, span, depth, h, thick=5, mat="walnut", splay=0):
    for i in (-1, 1):
        for j in (-1, 1):
            x, y = i * span * 0.5, j * depth * 0.5
            if splay:
                px, py = x + i * splay, y + j * splay
                m.rod(mat, (px, py, 1), (x, y, h), thick / 2, n=24)
                m.disk("brass", (px, py, 1), thick * 0.536, 2)
            else:
                m.box(mat, (x, y, h * 0.5), (thick, thick, h), 0.54)


def pull(m, x, y, z, w=11):
    for s in (-1, 1):
        m.rod("bronze", (x + s * w * 0.44, y, z), (x + s * w * 0.44, y - 2.91, z), 0.565)
    m.rod("brass", (x - w * 0.54, y - 2.91, z), (x + w * 0.54, y - 2.91, z), 0.827)


@furniture("Writing desk", "office wood study drawers table", 23, 30)
def desk(m):
    m.box("walnut", (0, 0, 73.06), (139, 68, 3.88), 1.17)
    m.box("oak", (0, 0, 70.83), (135.5, 64.91, 2.01), 0.92)
    legs(m, 124.64, 54.83, 70.67, 5.81)
    m.box("walnut", (0, 26.79, 54.77), (124.86, 3.49, 30.96), 0.89)
    m.box("walnut", (39, 0, 44.57), (46.33, 56.63, 52.29), 1.33)
    for i in range(3):
        m.box("oak", (39, -28.83, 27.33 + 16.68 * i), (44.53, 2.21, 15.69), 0.69)
        pull(m, 39, -29.92, 27.33 + 16.68 * i, 14.7)
    m.surface("top", (0, 0, 75), 135, 64)
    m.anchor("knees", (-21, -32, 48))


@furniture("Reception counter", "front desk hotel lobby ledge service registration", 25, 30)
def reception(m):
    # Guest side toward -Y. The recessed staff worktop stays below the ledge.
    m.box("walnut", (0, 0, 5.41), (217.34, 74.21, 10.82), 0.64)
    m.box("walnut", (0, -28.55, 56), (220, 22.9, 100), 0.89)
    for side in (-1, 1):
        m.box("walnut", (side * 106.5, 0, 40.97), (7, 80, 69.06), 0.62)
    for i in range(30):
        m.box("oak", ((i - 14.5) * 7.25, -40.81, 57.28), (5.29, 1.86, 91.84), 0.73)
    for z in (11.08, 102.72):
        m.box("brass", (0, -41.87, z), (219.93, 2.11, 2.79), 0.61)
    m.box("stone", (0, -29.42, 107.46), (228, 38, 5.08), 1)
    m.box("oak", (0, 12.1, 75.37), (219.97, 58, 3.26), 0.73)
    m.surface("ledge", (0, -29.42, 110), 224, 34)
    m.surface("staff", (0, 14.5, 77), 202, 49)
    m.anchor("guest", (0, -70, 0))
    m.anchor("clerk", (0, 65, 0))


@furniture("Dining table", "family kitchen dinner table oak", 24, 29)
def dining_table(m):
    legs(m, 141, 73, 71.3, 7.26, "oak")
    for side in (-1, 1):
        m.box("oak", (0, side * 36.5, 65.4), (140, 4.2, 11.67), 0.62)
        m.box("oak", (side * 70.5, 0, 65.4), (4.2, 72, 11.67), 0.62)
    m.box("oak", (0, 0, 73), (165, 92, 4), 1.42)
    m.surface("top", (0, 0, 75), 160, 87)


@furniture("Cafe table", "bistro patio cafe marble round table", 24, 27)
def cafe_table(m):
    m.lathe(
        "iron",
        [
            (0, 25.6),
            (1.47, 26.41),
            (3.52, 25.17),
            (4.38, 10.78),
            (5.96, 5.45),
            (10.67, 3.48),
            (59.44, 3.48),
            (64.58, 5.61),
            (69.88, 13.76),
        ],
        64,
    )
    m.disk("brass", (0, 0, 69.99), 37.26, 1.74, n=64)
    m.disk("stone", (0, 0, 72.35), 37.18, 3.3, n=64)
    m.surface("top", (0, 0, 74), 51, 51)


@furniture("Kitchen island", "kitchen bakery counter cabinet drawers prep", 22, 31)
def island(m):
    m.box("suede", (0, 0, 5.13), (160, 69.82, 10.26), 0.41)
    m.box("forest", (0, 0, 48.92), (168, 76, 79.84), 0.82)
    for x in (-54, 0, 54):
        for z, h in ((22, 22.11), (47, 25.61), (73.78, 25.94)):
            m.box("jade", (x, -38.87, z), (52.18, 2.61, h), 0.61)
            m.box("forest", (x, -40.12, z), (44.88, 0.7, h - 6.79), 0.32)
            pull(m, x, -40.37, z + h * 0.244, 23.4)
    m.box("stone", (0, 0, 90), (180, 92, 4), 1.25)
    m.surface("top", (0, 0, 92), 175, 87)


@furniture("Coffee table", "living room low table shelf walnut", 24, 28)
def coffee_table(m):
    legs(m, 98.82, 45, 39.74, 4.36, "walnut", 4.26)
    m.box("walnut", (0, 0, 40.81), (116, 62, 3.38), 1.39)
    m.box("oak", (0, 0, 14.22), (106.86, 54.11, 2.22), 1.03)
    m.surface("top", (0, 0, 42.5), 112, 58)
    m.surface("shelf", (0, 0, 15.33), 92, 50, 23.79)


@furniture("Bedside cabinet", "nightstand side table drawer bedroom", 22, 27)
def nightstand(m):
    legs(m, 39, 31, 13, 4, "walnut", 2.61)
    m.box("walnut", (0, 0, 34.4), (49, 40, 44.8), 0.97)
    for z in (24, 44.96):
        m.box("oak", (0, -20.5, z), (46.16, 2.71, 19.11), 0.63)
        pull(m, 0, -21.81, z)
    m.box("walnut", (0, 0, 57.48), (52, 43, 3.04), 1.11)
    m.surface("top", (0, 0, 59), 48, 39)


@furniture("Bookcase", "shelf bookshelves storage office library", 15, 28)
def bookcase(m):
    m.box("suede", (0, 0, 4), (87, 34, 8), 0.53)
    m.box("oak", (0, 16.52, 95.52), (84.32, 2.96, 177.04), 0.22)
    for s in (-1, 1):
        m.box("walnut", (s * 43.5, 0, 95.5), (3, 36, 177), 0.42)
    for i in range(6):
        z = 9.5 + 35 * i
        m.box("walnut", (0, 0, z), (92 if i == 5 else 84.64, 37, 3), 0.52)
        m.surface(
            "top" if i == 5 else "shelf_" + str(i + 1), (0, -1.5, z + 1.5), 82, 31, None if i == 5 else 32
        )


@furniture("Dining chair", "kitchen upholstered chair seat", 17, 30)
def chair(m):
    legs(m, 38.23, 36.77, 42.11, 4.61, "oak", 2.71)
    m.box("oak", (0, 0, 40.61), (45.57, 43.67, 4.79), 1.53)
    m.box("sage", (0, -1.69, 44.29), (47.47, 42.11, 5.42), 2.57, 6)
    for x in (-19.13, 19.13):
        m.rod("oak", (x, 18.4, 41), (x, 24.11, 86.42), 2.29)
    m.box("oak", (0, 23.06, 79.42), (46, 4.76, 17), 2.29, 5, rotate=(-7, 0, 0))
    m.surface("seat", (0, -2.16, 47), 40, 34)
    m.anchor("sit", (0, 1.12, 47))


@furniture("Counter stool", "bar seat kitchen stool", 23, 26)
def stool(m):
    legs(m, 22.62, 22.62, 62, 4.71, "walnut", 6.5)
    m.hoop("brass", (0, 0, 23.58), 21.85, 1.33, segments=56)
    m.disk("walnut", (0, 0, 61.72), 19.28, 3.96, n=48)
    m.lathe(
        "leather",
        [(63.62, 18.48), (63.93, 19.77), (64.82, 20.31), (67.53, 20.31), (68.25, 19.94), (69, 18.21)],
        56,
    )
    m.surface("seat", (0, 0, 69), 25, 25)
    m.anchor("sit", (0, 0, 69))


def lounge(m, seats, fabric):
    outer = 28 + seats * 68
    legs(m, outer - 23, 66.78, 14.72, 6.52, "walnut", 3.77)
    m.box("walnut", (0, 0, 14.59), (outer - 5.7, 82.5, 6.41), 2.07)
    m.box(fabric, (0, 0, 24.38), (outer, 86.76, 16.64), 5.69, 5)
    m.box(fabric, (0, 35.41, 50.36), (outer - 0.34, 16.74, 64.73), 7.01, 6)
    for side in (-1, 1):
        m.box(fabric, (side * (outer / 2 - 6.91), -2, 44.52), (14.32, 84.84, 42.72), 6.81, 7)
    for i in range(seats):
        x = 68 * (i - (seats - 1) / 2)
        m.box(fabric, (x, -9.18, 37.94), (67.71, 69.83, 14.12), 5.98, 7)
        m.box(fabric, (x, 21.73, 62.71), (67.91, 20.23, 44.62), 8.97, 7, rotate=(-9, 0, 0))
        label = "" if seats == 1 else "_" + str(i + 1)
        m.surface("seat" + label, (x, -15.51, 45), 54, 44)
        m.anchor("sit" + label, (x, -8.59, 45))


@furniture("Reading armchair", "living room upholstered lounge seat", 19, 31)
def armchair(m):
    lounge(m, 1, "ochre")


@furniture("Three seat sofa", "living room velvet couch lounge", 21, 32)
def sofa(m):
    lounge(m, 3, "velvet")


@furniture("Lobby bench", "hotel hall entry waiting seat luggage", 21, 29)
def bench(m):
    legs(m, 118.61, 32, 37.21, 5.26, "walnut", 2.91)
    m.box("walnut", (0, 0, 37.21), (133, 46, 4.82), 1.86)
    m.box("leather", (0, 0, 42.4), (132, 45.24, 7.2), 3.49, 5)
    m.surface("seat", (0, 0, 46), 123, 37)
    for x, label in ((-33, "left"), (33, "right")):
        m.anchor(label, (x, 0, 46))


@furniture("Double bed", "bedroom hotel mattress duvet pillows", 29, 32)
def bed(m):
    legs(m, 135, 187, 19, 8.19)
    m.box("walnut", (0, 0, 22), (164, 210, 22), 4.62, 5)
    m.box("walnut", (0, 103, 67.66), (170, 9, 110), 4.19, 5)
    m.box("sage", (0, 96, 80.07), (159, 10.62, 72.08), 5.17, 5)
    m.box("flax", (0, -3.5, 43.23), (160, 199, 24.46), 7.03, 5)
    m.box("linen", (0, -34.21, 54.09), (166.56, 145.42, 9.82), 4.42, 6)
    m.box("flax", (0, 31.17, 58.32), (166.23, 17.68, 4.92), 2.33, 6)
    for s in (-1, 1):
        m.box("flax", (s * 38, 65.16, 63), (73, 48.04, 17.56), 8.37, 7, rotate=(6, 0, 0))
    m.surface("duvet", (0, -40, 59), 154, 119)
    m.anchor("left", (-38, 62, 71.19))
    m.anchor("right", (38, 62, 71.19))


@furniture("Entry console", "hallway sideboard slim hall table", 20, 28)
def console(m):
    legs(m, 108, 27, 81.5, 5, "iron")
    m.box("walnut", (0, 0, 81.5), (124, 38, 5), 1.07)
    m.box("walnut", (0, 0, 68.95), (115, 33.76, 20.39), 0.96)
    for x in (-27.74, 27.74):
        m.box("oak", (x, -17, 69.11), (54.51, 2.86, 17.71), 0.62)
        pull(m, x, -18.35, 69.11)
    m.box("walnut", (0, 0, 18.35), (115.53, 34.57, 3.35), 0.93)
    m.surface("top", (0, 0, 84), 120, 34)
    m.surface("shelf", (0, 0, 20.025), 101, 31, 38.73)
