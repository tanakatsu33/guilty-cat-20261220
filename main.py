"""A very innocent cat. Standard-library-only deterministic PNG illustration."""
import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = H = SIZE * SS
INK = '#302525'
CREAM = '#fff2d9'
ORANGE = '#f5a044'
STRIPE = '#d46b2d'
COFFEE = '#65402c'
pixels = bytearray(bytes.fromhex('fff2d9') * (W * H))


def rgb(color):
    return tuple(bytes.fromhex(color.lstrip('#')))


def span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    if x1 > x0:
        start = (y * W + x0) * 3
        pixels[start:start + (x1 - x0) * 3] = bytes(rgb(color)) * (x1 - x0)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, int(y0 * SS)), min(H, int(y1 * SS))):
        span(y, x0 * SS, x1 * SS, color)


def ellipse(cx, cy, rx, ry, fill, outline=None, width=7):
    if outline:
        ellipse(cx, cy, rx, ry, outline)
        ellipse(cx, cy, rx - width, ry - width, fill)
        return
    if rx <= 0 or ry <= 0:
        return
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(max(0, math.floor(cy - ry)), min(H, math.ceil(cy + ry))):
        q = ((y + .5 - cy) / ry) ** 2
        if q < 1:
            dx = rx * math.sqrt(1 - q)
            span(y, math.ceil(cx - dx - .5), math.ceil(cx + dx - .5), fill)


def polygon(points, fill, outline=None, width=7):
    pts = [(x * SS, y * SS) for x, y in points]
    for y in range(max(0, math.floor(min(p[1] for p in pts))),
                   min(H, math.ceil(max(p[1] for p in pts)))):
        intersections = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if min(y1, y2) <= y + .5 < max(y1, y2):
                intersections.append(x1 + (y + .5 - y1) * (x2 - x1) / (y2 - y1))
        intersections.sort()
        for a, b in zip(intersections[::2], intersections[1::2]):
            span(y, math.ceil(a - .5), math.ceil(b - .5), fill)
    if outline:
        line(points + points[:1], outline, width)


def line(points, color=INK, width=7):
    r = width / 2
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        length = math.hypot(x2 - x1, y2 - y1)
        if length:
            dx, dy = -(y2 - y1) * r / length, (x2 - x1) * r / length
            polygon([(x1 + dx, y1 + dy), (x2 + dx, y2 + dy),
                     (x2 - dx, y2 - dy), (x1 - dx, y1 - dy)], color)
    for x, y in points:
        ellipse(x, y, r, r, color)


def path(start, curves, fill=None, outline=INK, width=7):
    """Sample cubic Beziers, optionally fill the closed silhouette."""
    points = [start]
    x0, y0 = start
    for x1, y1, x2, y2, x3, y3 in curves:
        for i in range(1, 25):
            t = i / 24
            u = 1 - t
            points.append((u**3*x0 + 3*u*u*t*x1 + 3*u*t*t*x2 + t**3*x3,
                           u**3*y0 + 3*u*u*t*y1 + 3*u*t*t*y2 + t**3*y3))
        x0, y0 = x3, y3
    if fill:
        polygon(points, fill)
    if outline:
        line(points + ([points[0]] if fill else []), outline, width)


def rounded_rect(x0, y0, x1, y1, radius, color):
    rect(x0 + radius, y0, x1 - radius, y1, color)
    rect(x0, y0 + radius, x1, y1 - radius, color)
    for x in (x0 + radius, x1 - radius):
        for y in (y0 + radius, y1 - radius):
            ellipse(x, y, radius, radius, color)


FONT = {
    'A': ['01110','11011','11011','11111','11011','11011','11011'],
    'E': ['11111','11000','11000','11110','11000','11000','11111'],
    'G': ['01111','11000','11000','11011','11011','11011','01110'],
    'H': ['11011','11011','11011','11111','11011','11011','11011'],
    'I': ['11111','01110','01110','01110','01110','01110','11111'],
    'K': ['11011','11011','11110','11100','11110','11011','11011'],
    'L': ['11000','11000','11000','11000','11000','11000','11111'],
    'N': ['11001','11101','11101','11011','11011','11001','11001'],
    'O': ['01110','11011','11011','11011','11011','11011','01110'],
    'R': ['11110','11011','11011','11110','11100','11010','11011'],
    'S': ['01111','11000','11000','01110','00011','00011','11110'],
    'T': ['11111','01110','01110','01110','01110','01110','01110'],
    'W': ['11011','11011','11011','11011','11111','11111','01010'],
    '1': ['00100','01100','00100','00100','00100','00100','01110'],
    '2': ['01110','11011','00011','00110','01100','11000','11111'],
    '3': ['11110','00011','00011','01110','00011','00011','11110'],
    '.': ['00000','00000','00000','00000','00000','00110','00110'],
    ' ': ['00000'] * 7,
}


def text(message, x, y, scale, color=INK):
    for char in message.upper():
        for row, bits in enumerate(FONT[char]):
            for col, bit in enumerate(bits):
                if bit == '1':
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, color)
        x += 6 * scale


def centered(message, y, scale, color=INK):
    text(message, (SIZE - (len(message) * 6 - 1) * scale) / 2, y, scale, color)


def paw(cx, cy, size, angle=0):
    """Four toes and a broad pad, with optional rotation."""
    def spot(x, y, rx, ry):
        pts = []
        for i in range(36):
            a = i * math.tau / 36
            u, v = (x + rx * math.cos(a)) * size, (y + ry * math.sin(a)) * size
            pts.append((cx + u * math.cos(angle) - v * math.sin(angle),
                        cy + u * math.sin(angle) + v * math.cos(angle)))
        polygon(pts, COFFEE)
    spot(0, .25, .43, .34)
    for x, y in [(-.48, -.22), (-.18, -.49), (.18, -.49), (.48, -.22)]:
        spot(x, y, .15, .20)


def marker(x, y, number):
    polygon([(x - 31, y + 23), (x, y - 34), (x + 30, y + 23)], '#ffda57', INK, 4)
    polygon([(x, y - 34), (x + 30, y + 23), (x + 45, y + 16), (x + 14, y - 33)], '#e9af32', INK, 4)
    text(str(number), x - 10, y - 12, 4, INK)


# Warm wall and an uncluttered wooden counter.
rect(0, 0, 1024, 654, CREAM)
rect(0, 654, 1024, 1024, '#dca675')
rect(0, 654, 1024, 668, '#b8794d')
line([(0, 654), (1024, 654)], INK, 7)
line([(35, 809), (183, 809)], '#bd8255', 4)
line([(843, 824), (996, 824)], '#bd8255', 4)
ellipse(354, 770, 242, 37, '#bb7e52')
ellipse(782, 775, 189, 33, '#bb7e52')

# Upright, very proper body, with a tail curled around the feet.
path((230, 442), [(175, 505, 183, 666, 164, 734),
                  (145, 797, 523, 805, 524, 738),
                  (521, 640, 508, 494, 458, 441)], ORANGE)
path((220, 592), [(234, 519, 429, 510, 457, 597),
                  (475, 652, 463, 737, 441, 758),
                  (408, 785, 259, 780, 232, 747),
                  (212, 718, 207, 639, 220, 592)], '#ffe3ad', outline=None)
# Side stripes, kept away from the chest evidence.
path((194, 559), [(213, 560, 223, 572, 230, 581)], outline=STRIPE, width=16)
path((190, 601), [(212, 603, 219, 611, 224, 621)], outline=STRIPE, width=16)
path((480, 555), [(458, 559, 455, 568, 453, 579)], outline=STRIPE, width=16)
path((493, 601), [(472, 606, 468, 613, 465, 628)], outline=STRIPE, width=16)
paw(339, 561, 54, -.12)
# Front legs and matched tidy paws.
path((268, 626), [(267, 672, 266, 714, 264, 745),
                  (244, 777, 319, 787, 337, 756),
                  (340, 724, 338, 676, 338, 647)], '#ffb458', width=6)
path((352, 647), [(352, 681, 353, 727, 352, 755),
                  (368, 785, 439, 777, 423, 746),
                  (420, 706, 419, 660, 414, 625)], '#ffb458', width=6)
for x in (283, 302, 380, 399):
    line([(x, 752), (x, 764)], STRIPE, 4)
path((203, 706), [(135, 684, 111, 740, 151, 779),
                  (182, 816, 340, 813, 392, 797),
                  (422, 787, 415, 756, 387, 759),
                  (320, 776, 189, 778, 194, 748)], ORANGE, width=8)
line([(167, 746), (151, 757)], STRIPE, 14)
line([(209, 777), (204, 797)], STRIPE, 15)
line([(263, 780), (262, 802)], STRIPE, 15)

# Huge head: sideways ears, fluffy cheeks, and enormous worried eyes.
path((170, 236), [(151, 207, 104, 175, 102, 151),
                  (142, 140, 201, 157, 239, 181),
                  (298, 155, 402, 157, 461, 184),
                  (500, 157, 548, 147, 580, 158),
                  (580, 189, 554, 221, 540, 243),
                  (594, 291, 603, 399, 565, 436),
                  (555, 444, 565, 459, 575, 461),
                  (528, 490, 481, 504, 446, 504),
                  (375, 530, 273, 516, 218, 496),
                  (178, 497, 133, 472, 119, 452),
                  (142, 449, 151, 440, 153, 431),
                  (113, 376, 125, 280, 170, 236)], ORANGE, width=9)
polygon([(124, 169), (186, 185), (177, 217)], '#e9a18b')
polygon([(553, 177), (493, 191), (532, 219)], '#e9a18b')
# Forehead tabby M and cheek stripes.
path((290, 178), [(292, 196, 300, 213, 311, 226)], outline=STRIPE, width=16)
path((345, 171), [(344, 189, 344, 204, 345, 217)], outline=STRIPE, width=18)
path((399, 179), [(398, 196, 390, 214, 381, 225)], outline=STRIPE, width=16)
line([(143, 345), (168, 356)], STRIPE, 14)
line([(144, 383), (170, 387)], STRIPE, 14)
line([(564, 345), (542, 354)], STRIPE, 14)
line([(567, 384), (542, 388)], STRIPE, 14)
# Cream muzzle is behind the eye outlines.
ellipse(344, 434, 103, 53, '#ffe9c5')
ellipse(249, 332, 83, 89, '#fffdf4', INK, 7)
ellipse(437, 332, 83, 89, '#fffdf4', INK, 7)
# Both pupils slide away from the coffee on the right.
for x in (201, 389):
    ellipse(x, 335, 24, 39, INK)
    ellipse(x - 7, 322, 8, 11, '#ffffff')
# Eyebrows lift toward the center: apprehension, not surprise.
path((186, 240), [(214, 223, 256, 199, 284, 211)], outline=INK, width=9)
path((382, 210), [(412, 197, 454, 222, 482, 240)], outline=INK, width=9)
polygon([(331, 414), (351, 414), (341, 425)], '#9d5544', INK, 4)
line([(326, 452), (354, 452)], INK, 6)
# Short stiff whiskers keep the expression readable.
line([(176, 420), (118, 409)], INK, 4)
line([(179, 439), (127, 445)], INK, 4)
line([(510, 419), (563, 407)], INK, 4)
line([(511, 438), (566, 443)], INK, 4)
# The one conspicuously nervous sweat drop.
path((611, 221), [(614, 244, 635, 257, 629, 274),
                  (618, 296, 592, 280, 597, 263),
                  (600, 250, 606, 237, 611, 221)], '#76cbd2', INK, 5)
line([(608, 260), (606, 268)], '#d9ffff', 5)

# Glossy spill, with a broad silhouette in front of the tipped mug.
path((750, 717), [(692, 696, 642, 723, 649, 746),
                  (584, 730, 567, 760, 615, 775),
                  (565, 797, 650, 823, 717, 803),
                  (761, 827, 844, 809, 842, 788),
                  (918, 795, 945, 753, 890, 744),
                  (866, 720, 803, 711, 750, 717)], COFFEE, width=6)
path((635, 782), [(658, 797, 699, 795, 719, 787)], outline='#bd8d60', width=7)
path((820, 775), [(844, 779, 867, 773, 880, 764)], outline='#a77750', width=5)
ellipse(579, 801, 10, 5, COFFEE)
# Handle drawn behind the mug: its visible hole is table-colored.
ellipse(893, 637, 62, 55, '#269e9f', INK, 8)
ellipse(893, 637, 34, 28, '#dca675', INK, 6)
# The cylindrical side runs horizontally, visibly resting on its side.
path((740, 599), [(791, 577, 851, 584, 884, 614),
                  (910, 643, 904, 703, 878, 728),
                  (847, 752, 786, 747, 737, 731),
                  (704, 701, 706, 631, 740, 599)], '#279fa1', width=8)
path((782, 611), [(815, 603, 847, 608, 862, 621)], outline='#8de1d8', width=10)
path((785, 730), [(818, 736, 850, 732, 867, 721)], outline='#17777e', width=10)
# Elliptical open mouth, cream rim and dark coffee inside.
ellipse(738, 664, 51, 72, '#bde9db', INK, 8)
ellipse(737, 665, 36, 55, '#3f2b24', INK, 5)
path((707, 691), [(722, 683, 752, 684, 767, 694),
                  (770, 713, 751, 726, 733, 721),
                  (718, 720, 712, 706, 707, 691)], COFFEE, outline=None)
# A continuous coffee ribbon connects the open rim to the puddle.
path((721, 712), [(712, 735, 706, 742, 681, 750),
                  (707, 768, 747, 758, 749, 739),
                  (747, 727, 750, 722, 751, 714)], COFFEE, outline=None)
# Two steam wisps rising from the fresh spill.
path((807, 730), [(791, 709, 825, 697, 810, 676),
                  (793, 658, 806, 644, 814, 636)], outline='#ead6b8', width=8)
path((850, 744), [(833, 728, 863, 712, 850, 695),
                  (839, 681, 847, 673, 853, 666)], outline='#ead6b8', width=7)
# Incriminating trail from the spill to the neatly paired paws.
paw(606, 725, 24, -.85)
paw(552, 751, 23, -.72)
paw(499, 737, 22, -.55)
paw(455, 765, 21, -.38)
marker(947, 749, 1)
marker(548, 811, 2)
marker(100, 747, 3)

# Spacious, high-contrast caption banner. Two lines remain readable at 300 px.
rounded_rect(22, 847, 1002, 1011, 23, INK)
rounded_rect(28, 853, 996, 1005, 18, '#fff6e4')
centered('It was like that', 871, 8)
centered('when I got here.', 941, 8)


def write_png(filename):
    """Box-filter the 2x RGB canvas and emit a lossless RGB PNG."""
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)  # PNG filter: None
        row0, row1 = y * SS * W * 3, (y * SS + 1) * W * 3
        for x in range(SIZE):
            a, b = row0 + x * SS * 3, row1 + x * SS * 3
            for c in range(3):
                raw.append((pixels[a+c] + pixels[a+3+c] + pixels[b+c] + pixels[b+3+c] + 2) // 4)
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
    assert len(png) < 1_048_576, 'Entry exceeds the one MiB limit'
    with open(filename, 'wb') as file:
        file.write(png)


if __name__ == '__main__':
    directory = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(directory, exist_ok=True)
    write_png(os.path.join(directory, 'entry.png'))
