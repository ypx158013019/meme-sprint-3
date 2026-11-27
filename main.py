"""Draw a garage sale that got a little too literal."""

import math
import os
from pathlib import Path
import struct
import zlib

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None


SIZE = 1024
INK = "#22162f"
TEXT_OUTLINE = "#000000"
GOLD = "#ffe460"
WHITE = "#fffaf0"
BACKGROUND = "#ffca58"

# Text, center position, preferred height in pixels, maximum width, and color.
CAPTIONS = (
    ("USER: MAKE ROOM IN THE GARAGE.", (512, 80), 44, 920, WHITE),
    ("I SOLD THE GARAGE.", (512, 862), 64, 910, GOLD),
    ("KEPT THE CAR.", (512, 947), 70, 910, WHITE),
)

FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
)

# Each glyph has seven rows. A hash marks a filled pixel.
BITMAP_FONT = {
    "A": ".###. ##.## ##.## ##### ##.## ##.## ##.##",
    "C": ".#### ##... ##... ##... ##... ##... .####",
    "D": "####. ##.## ##.## ##.## ##.## ##.## ####.",
    "E": "##### ##... ##... ####. ##... ##... #####",
    "G": ".#### ##... ##... ##.## ##.## ##.## .####",
    "H": "##.## ##.## ##.## ##### ##.## ##.## ##.##",
    "I": "##### .###. .###. .###. .###. .###. #####",
    "K": "##.## ##.## ####. ###.. ####. ##.## ##.##",
    "L": "##... ##... ##... ##... ##... ##... #####",
    "M": "##.## ##### ##### ##.## ##.## ##.## ##.##",
    "N": "##..# ###.# ##### ##.## ##.## ##.## ##.##",
    "O": ".###. ##.## ##.## ##.## ##.## ##.## .###.",
    "P": "####. ##.## ##.## ####. ##... ##... ##...",
    "R": "####. ##.## ##.## ####. ###.. ##.#. ##.##",
    "S": ".#### ##... ##... .###. ...## ...## ####.",
    "T": "##### .###. .###. .###. .###. .###. .###.",
    "U": "##.## ##.## ##.## ##.## ##.## ##.## .###.",
    ".": ".. .. .. .. .. ## ##",
    ":": ".. ## ## .. ## ## ..",
    " ": "... ... ... ... ... ... ...",
}


class Canvas:
    def box(self, bounds, fill, radius=0, outline=INK, width=8):
        if outline is None:
            self._rounded_rectangle(bounds, radius, fill)
            return
        self._rounded_rectangle(bounds, radius, outline)
        x0, y0, x1, y1 = bounds
        inner = (x0 + width, y0 + width, x1 - width, y1 - width)
        self._rounded_rectangle(inner, max(0, radius - width), fill)

    def oval(self, bounds, fill, outline=INK, width=8):
        if outline is None:
            self._ellipse(bounds, fill)
            return
        self._ellipse(bounds, outline)
        x0, y0, x1, y1 = bounds
        self._ellipse((x0 + width, y0 + width, x1 - width, y1 - width), fill)

    def shape(self, points, fill, outline=INK, width=8):
        self._polygon(points, fill)
        if outline is not None:
            self.line((*points, points[0]), outline, width)

    def line(self, points, fill=INK, width=8):
        radius = width / 2
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy)
            if length == 0:
                continue
            ox, oy = -dy * radius / length, dx * radius / length
            self._polygon(
                ((x0 + ox, y0 + oy), (x1 + ox, y1 + oy),
                 (x1 - ox, y1 - oy), (x0 - ox, y0 - oy)),
                fill,
            )
        for x, y in points:
            self._ellipse((x - radius, y - radius, x + radius, y + radius), fill)

    def caption(self, label, center, height, max_width, color):
        stroke = 5
        glyphs = [BITMAP_FONT[char].split() for char in label]
        columns = sum(len(glyph[0]) + 1 for glyph in glyphs) - 1
        scale = min(height // 7, (max_width - 2 * stroke) // columns)
        x = center[0] - columns * scale // 2
        y = center[1] - 7 * scale // 2
        blocks = []
        for glyph in glyphs:
            for row, pixels in enumerate(glyph):
                for column, pixel in enumerate(pixels):
                    if pixel == "#":
                        left = x + column * scale
                        top = y + row * scale
                        blocks.append((left, top, left + scale - 1, top + scale - 1))
            x += (len(glyph[0]) + 1) * scale
        for x0, y0, x1, y1 in blocks:
            self._rounded_rectangle(
                (x0 - stroke, y0 - stroke, x1 + stroke, y1 + stroke), 2, TEXT_OUTLINE
            )
        for block in blocks:
            self._rounded_rectangle(block, 0, color)


class PillowCanvas(Canvas):
    SCALE = 2

    def __init__(self):
        self.image = Image.new("RGB", (SIZE * self.SCALE, SIZE * self.SCALE), BACKGROUND)
        self.draw = ImageDraw.Draw(self.image)
        self.font_path = self._find_font()

    def _find_font(self):
        bundled = Path(ImageFont.__file__).parent / "fonts"
        paths = (*FONT_PATHS, bundled / "DejaVuSans-Bold.ttf",
                 bundled / "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf")
        for path in paths:
            try:
                ImageFont.truetype(str(path), 24)
            except (OSError, ImportError):
                continue
            return str(path)
        return None

    def _scaled(self, values):
        return tuple(round(value * self.SCALE) for value in values)

    def _polygon(self, points, fill):
        self.draw.polygon([self._scaled(point) for point in points], fill=fill)

    def _rounded_rectangle(self, bounds, radius, fill):
        if radius:
            self.draw.rounded_rectangle(
                self._scaled(bounds), radius=radius * self.SCALE, fill=fill
            )
        else:
            self.draw.rectangle(self._scaled(bounds), fill=fill)

    def _ellipse(self, bounds, fill):
        self.draw.ellipse(self._scaled(bounds), fill=fill)

    def caption(self, label, center, height, max_width, color):
        stroke = 5 * self.SCALE
        # Font sizes are em heights. Start a little above the requested ink height.
        size = round(height * self.SCALE * 1.45)
        while size > 0:
            try:
                if self.font_path:
                    font = ImageFont.truetype(self.font_path, size)
                else:
                    font = ImageFont.load_default(size=size)
            except (OSError, TypeError, ImportError):
                break
            x0, y0, x1, y1 = self.draw.textbbox(
                (0, 0), label, font=font, stroke_width=stroke
            )
            if y1 - y0 < height * self.SCALE / 2:
                break
            if x1 - x0 <= max_width * self.SCALE and y1 - y0 <= (height + 10) * self.SCALE:
                x, y = self._scaled(center)
                self.draw.text(
                    (x - (x1 + x0) // 2, y - (y1 + y0) // 2),
                    label, font=font, fill=color, stroke_width=stroke, stroke_fill=TEXT_OUTLINE,
                )
                return
            size -= self.SCALE
        super().caption(label, center, height, max_width, color)

    def save(self, path):
        resampling = getattr(Image, "Resampling", Image)
        self.image.resize((SIZE, SIZE), resampling.LANCZOS).save(
            path, format="PNG", compress_level=9
        )


class BitmapCanvas(Canvas):
    def __init__(self):
        self.pixels = bytearray(self._rgb(BACKGROUND) * (SIZE * SIZE))

    @staticmethod
    def _rgb(color):
        return bytes.fromhex(color[1:])

    def _span(self, y, x0, x1, rgb):
        x0, x1 = max(0, x0), min(SIZE - 1, x1)
        if 0 <= y < SIZE and x0 <= x1:
            start = (y * SIZE + x0) * 3
            end = (y * SIZE + x1 + 1) * 3
            self.pixels[start:end] = rgb * (x1 - x0 + 1)

    def _rounded_rectangle(self, bounds, radius, fill):
        x0, y0, x1, y1 = bounds
        rgb = self._rgb(fill)
        for y in range(y0, y1 + 1):
            dy = max(y0 + radius - y, y - (y1 - radius), 0)
            inset = radius - math.isqrt(radius * radius - dy * dy)
            self._span(y, x0 + inset, x1 - inset, rgb)

    def _ellipse(self, bounds, fill):
        x0, y0, x1, y1 = bounds
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        cx, cy = x0 + rx, y0 + ry
        rgb = self._rgb(fill)
        for y in range(math.ceil(y0), math.floor(y1) + 1):
            half_width = rx * math.sqrt(max(0, 1 - ((y - cy) / ry) ** 2))
            self._span(y, math.ceil(cx - half_width), math.floor(cx + half_width), rgb)

    def _polygon(self, points, fill):
        edges = tuple(zip(points, (*points[1:], points[0])))
        top = math.ceil(min(y for _, y in points))
        bottom = math.ceil(max(y for _, y in points))
        rgb = self._rgb(fill)
        for y in range(top, bottom):
            crossings = sorted(
                x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                for (x0, y0), (x1, y1) in edges
                if min(y0, y1) <= y < max(y0, y1)
            )
            for left, right in zip(crossings[::2], crossings[1::2]):
                self._span(y, math.ceil(left), math.floor(right), rgb)

    @staticmethod
    def _chunk(kind, data):
        return (
            struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    def save(self, path):
        stride = SIZE * 3
        scanlines = b"".join(
            b"\0" + self.pixels[offset:offset + stride]
            for offset in range(0, len(self.pixels), stride)
        )
        header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
        path.write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + self._chunk(b"IHDR", header)
            + self._chunk(b"IDAT", zlib.compress(scanlines, level=9))
            + self._chunk(b"IEND", b"")
        )


def draw_driveway(c):
    c.box((20, 167, 1004, 792), INK, radius=31, outline=None)
    c.box((23, 164, 1001, 781), "#ffe1aa", radius=30)
    c.oval((274, 194, 735, 624), "#ffd066", outline=None)
    c.oval((296, 214, 713, 605), "#ffdc81", outline=None)

    for x, y in ((75, 280), (801, 260)):
        c.oval((x + 19, y - 23, x + 91, y + 38), "#fff3d8", outline=None)
        c.oval((x + 65, y - 5, x + 141, y + 38), "#fff3d8", outline=None)
        c.box((x, y + 13, x + 163, y + 38), "#fff3d8", radius=12, outline=None)

    c.shape(
        ((31, 609), (144, 585), (321, 606), (467, 591), (670, 617),
         (850, 585), (993, 608), (993, 751), (981, 771), (45, 772), (31, 754)),
        "#9fe0af", outline=None,
    )
    c.shape(((303, 771), (421, 613), (637, 613), (764, 771)), "#ffedbf", outline=None)
    c.shape(((339, 771), (442, 627), (619, 627), (727, 771)), "#f4d499", outline=None)
    c.line(((417, 608), (655, 597), (714, 657), (362, 670), (417, 608)), "#a36f59", 7)
    for x, y in ((71, 734), (279, 704), (906, 739), (971, 662)):
        c.line(((x, y), (x - 13, y - 13)), "#309d83", 6)
        c.line(((x, y), (x + 5, y - 17)), "#309d83", 6)
    c.oval((311, 714, 716, 766), "#bc9978", outline=None)


def draw_garage(c):
    blue = "#77c6ff"
    deep_blue = "#4796df"
    coral = "#ff735f"

    # Lifting straps tuck behind the roof and meet at the crane's hook.
    c.line(((546, 172), (546, 219)), INK, 13)
    c.line(((538, 239), (433, 345)), INK, 13)
    c.line(((555, 239), (710, 371)), INK, 13)
    c.line(((538, 239), (433, 345)), GOLD, 5)
    c.line(((555, 239), (710, 371)), GOLD, 5)
    c.oval((525, 214, 567, 256), GOLD, width=7)
    c.oval((539, 228, 553, 242), INK, outline=None)
    c.line(((281, 370), (296, 349)), "#bb672f", 8)
    c.line(((240, 405), (260, 376)), "#bb672f", 8)
    c.line(((774, 455), (789, 431)), "#bb672f", 8)

    c.shape(((301, 416), (448, 310), (642, 410), (642, 536), (301, 558)), blue)
    c.shape(((642, 410), (739, 362), (739, 482), (642, 536)), deep_blue)
    for y in (437, 471, 505):
        c.line(((650, y), (733, y - 45)), "#3182c3", 4)
    c.shape(((301, 542), (642, 520), (739, 466), (739, 483), (642, 537), (301, 559)),
            "#375c8b", width=6)

    c.shape(((341, 431), (597, 415), (597, 537), (341, 554)), INK, width=6)
    c.shape(((355, 442), (583, 428), (583, 525), (355, 541)), "#fff1c9", outline=None)
    for y in (463, 487, 511):
        c.line(((357, y), (581, y - 14)), "#ae867d", 5)
    c.line(((455, 519), (485, 517)), INK, 7)
    c.shape(((420, 385), (477, 382), (477, 405), (420, 409)), "#2a4c73", width=6)
    c.line(((445, 388), (445, 402)), blue, 4)

    c.shape(((438, 299), (549, 253), (758, 357), (643, 410)), coral)
    c.line(((507, 276), (711, 380)), "#c74352", 6)
    c.line(((470, 291), (674, 395)), "#c74352", 6)
    c.shape(((644, 408), (758, 357), (758, 376), (644, 430)), "#c74352")
    c.shape(((276, 424), (438, 299), (648, 408), (638, 430), (441, 325), (292, 443)),
            "#ff8d79")

    # The price tag hangs from the eave.
    c.line(((706, 391), (715, 432)), INK, 6)
    c.shape(((693, 446), (713, 423), (743, 431), (770, 492), (719, 513)),
            "#ff86b5", width=7)
    c.oval((708, 435, 720, 447), INK, outline=None)
    c.line(((747, 454), (725, 460), (725, 469), (747, 469), (751, 480), (729, 488)), INK, 6)
    c.line(((730, 450), (747, 491)), INK, 5)


def draw_car(c):
    c.oval((375, 685, 449, 751), INK, outline=None)
    c.oval((578, 684, 652, 750), INK, outline=None)
    c.shape(((347, 680), (379, 657), (415, 651), (453, 604), (548, 600),
             (604, 645), (644, 647), (675, 667), (680, 710), (652, 723),
             (368, 723), (345, 706)), "#3e77ff")
    c.shape(((426, 651), (461, 616), (543, 613), (588, 647)), "#b9ebff", width=7)
    c.line(((504, 616), (512, 648)), INK, 7)
    c.line(((466, 644), (484, 627)), WHITE, 5)
    c.line(((536, 640), (547, 628)), WHITE, 5)
    c.line(((456, 698), (568, 696)), "#1e4cbd", 6)
    c.line(((519, 671), (546, 670)), INK, 6)
    c.box((350, 674, 382, 690), GOLD, radius=6, width=4)
    c.box((652, 663, 674, 679), "#ff7082", radius=6, width=4)
    for x in (412, 615):
        c.oval((x - 31, 686, x + 31, 748), "#352b4e", width=6)
        c.oval((x - 15, 702, x + 15, 732), "#d2dded", width=4)


def draw_owner(c):
    skin = "#c77550"
    light_skin = "#e29269"
    purple = "#ad82f6"

    c.oval((72, 741, 302, 771), "#60b79b", outline=None)
    c.shape(((111, 687), (215, 679), (262, 703), (282, 764), (86, 764), (88, 722)), purple)
    c.line(((116, 758), (125, 721)), "#734acd", 7)
    c.line(((240, 757), (226, 722)), "#734acd", 7)
    c.box((143, 651, 205, 709), skin, radius=20)

    # Both hands are up before the owner has a chance to put the garage back.
    c.line(((109, 733), (81, 693), (72, 645)), INK, 42)
    c.line(((109, 733), (81, 693), (72, 645)), purple, 27)
    c.line(((244, 729), (270, 687), (278, 631)), INK, 43)
    c.line(((244, 729), (270, 687), (278, 631)), purple, 28)
    for x, y in ((73, 631), (277, 619)):
        c.box((x - 19, y - 29, x + 20, y + 19), light_skin, radius=16, width=6)
        c.line(((x - 5, y - 22), (x - 5, y - 6)), INK, 4)
        c.line(((x + 5, y - 22), (x + 5, y - 7)), INK, 4)

    c.oval((93, 575, 135, 634), skin, width=6)
    c.oval((215, 565, 258, 624), light_skin, width=6)
    c.oval((109, 514, 242, 685), light_skin)
    c.shape(((106, 575), (98, 541), (108, 512), (129, 501), (115, 484),
             (152, 490), (174, 474), (200, 496), (226, 493), (243, 513),
             (246, 546), (231, 563), (219, 535), (181, 544), (197, 523),
             (150, 553), (130, 543), (124, 581)), "#473050")
    for x, y in ((152, 573), (198, 565)):
        c.oval((x - 19, y - 16, x + 20, y + 24), WHITE, width=5)
        c.oval((x - 2, y - 13, x + 13, y + 7), INK, outline=None)
    c.line(((138, 552), (155, 548)), INK, 5)
    c.line(((184, 542), (202, 537)), INK, 5)
    c.line(((175, 597), (182, 602), (175, 608)), "#8a453b", 5)
    c.oval((153, 615, 197, 666), INK, outline=None)
    c.oval((165, 646, 187, 659), "#fa7a81", outline=None)
    c.line(((74, 524), (58, 509)), "#a44dc0", 8)
    c.line(((66, 552), (44, 548)), "#a44dc0", 8)


def draw_agent(c):
    teal = "#39cbbf"
    dark_teal = "#269695"
    lime = "#d9fb6b"

    c.oval((733, 740, 968, 772), "#60b79b", outline=None)
    c.box((797, 707, 923, 763), "#493c63", radius=25)
    for x in (825, 858, 891):
        c.oval((x - 9, 725, x + 9, 744), "#a58ab6", outline=None)
    c.box((788, 635, 938, 729), teal, radius=30)
    c.line(((927, 676), (953, 688), (960, 673)), INK, 23)
    c.line(((927, 676), (953, 688), (960, 673)), dark_teal, 11)
    c.oval((948, 650, 975, 679), teal, width=6)
    c.line(((837, 699), (850, 709), (871, 709), (886, 696)), dark_teal, 6)

    c.line(((862, 546), (874, 509)), INK, 9)
    c.oval((861, 488, 889, 516), GOLD, width=6)
    c.box((746, 550, 788, 635), dark_teal, radius=17, width=7)
    c.box((927, 550, 970, 635), dark_teal, radius=17, width=7)
    c.box((766, 528, 950, 656), teal, radius=31)
    c.box((783, 544, 932, 637), "#26485d", radius=22, width=6)
    c.line(((800, 581), (812, 568), (825, 568), (837, 581)), lime, 8)
    c.line(((878, 581), (891, 568), (904, 568), (916, 581)), lime, 8)
    c.shape(((833, 597), (881, 597), (876, 610), (868, 617), (846, 617), (838, 610)),
            lime, outline=None)

    c.line(((806, 683), (780, 701), (759, 686)), INK, 24)
    c.line(((806, 683), (780, 701), (759, 686)), dark_teal, 12)
    c.box((731, 649, 781, 710), "#55417a", radius=12, width=6)
    c.line(((741, 651), (735, 637)), INK, 5)
    c.oval((746, 658, 770, 680), "#ff7990", width=4)
    c.line(((746, 695), (764, 695)), "#a98bd6", 5)
    c.line(((724, 638), (715, 627)), "#d15270", 6)
    c.line(((719, 654), (704, 652)), "#d15270", 6)


def draw_caption_panels(c):
    # The prompt sits in a speech bubble above the scene.
    c.box((23, 31, 1001, 145), INK, radius=29, outline=None)
    c.shape(((100, 120), (172, 120), (116, 171)), "#226d80")
    c.box((23, 20, 1001, 138), "#226d80", radius=29)
    c.shape(((106, 128), (152, 128), (118, 161)), "#226d80", outline=None)

    # The agent's two-line reply fills the panel below the driveway.
    c.box((23, 813, 1001, 1005), INK, radius=29, outline=None)
    c.box((23, 801, 1001, 992), "#563477", radius=29)

    for caption in CAPTIONS:
        c.caption(*caption)


def draw_meme(c):
    # The garage hangs above the parked car, with the owner on the left
    # and the agent holding the crane remote on the right.
    draw_driveway(c)
    draw_garage(c)
    draw_car(c)
    draw_owner(c)
    draw_agent(c)
    draw_caption_panels(c)


def main():
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", os.environ.get("OUTPUT_DIR", "/output")))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "entry.png"
    canvas = PillowCanvas() if Image is not None else BitmapCanvas()
    draw_meme(canvas)
    canvas.save(output_path)
    output_path.chmod(0o644)


if __name__ == "__main__":
    main()
