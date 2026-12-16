"""Hand-pixelled static model studies. All coordinates are on the 96 px grid."""
from PIL import Image, ImageDraw

SWATCHES = (
    # Ink and hair
    ('0123456', '0e1020 181c32 222942 313c59 475674 778aa9 adc4e2'),
    # Complexion from the shadow below the chin to the lit cheek
    ('rstuvw', '955367 d98889 f3a7a2 f9c7b6 ffe5d5 fff0e2'),
    # Iris
    ('ijk', '253958 497c9c 8bcedf'),
    # Uniform / shirt
    ('abcde', '191a2a 303344 474b60 696e85 9499af'),
    ('fgW', 'b4bbd5 e2e5f6 fffef9'),
    # Wine ribbon and highlights on leather
    ('RBCD', '51142f 90203e c43351 f6707c'),
    ('G', 'e7c190'),
    ('xyz', '422633 804841 c38560'),
)
PALETTE = {code: bytes.fromhex(h) for keys, ramp in SWATCHES
           for code, h in zip(keys, ramp.split(), strict=True)}
assert len(set(PALETTE.values())) == 32
RGB = {code: tuple(rgb) + (255,) for code, rgb in PALETTE.items()}


class Pen:
    """Draw a cluster, an open stroke, a row table or individual pixels."""
    def __init__(self, canvas=None, *, x=0, y=0, direction=1):
        self.im = canvas if canvas is not None else Image.new('RGBA', (96, 96))
        self.d = ImageDraw.Draw(self.im)
        self.x, self.y, self.direction = x, y, direction

    def shift(self, x, y=0):
        return Pen(self.im, x=self.x+self.direction*x, y=self.y+y, direction=self.direction)

    def mirror(self, twice_axis=96):
        return Pen(self.im, x=self.x+self.direction*twice_axis, y=self.y, direction=-self.direction)

    def xy(self, x, y):
        return self.x+x*self.direction, self.y+y

    def coords(self, coords):
        return [self.xy(*pt) for pt in coords]

    def fill(self, color, *coords):
        self.d.polygon(self.coords(coords), fill=RGB[color])

    def line(self, color, *coords):
        self.d.line(self.coords(coords), fill=RGB[color])

    def dots(self, color, *coords):
        self.d.point(self.coords(coords), fill=RGB[color])

    def rows(self, color, y, pairs):
        for dy, (a, b) in enumerate(pairs):
            self.line(color, (a, y+dy), (b, y+dy))

    def stamp(self, x, y, *rows):
        """A dot preserves the underlying layer, a dash cuts out empty space."""
        for j, row in enumerate(rows):
            for i, key in enumerate(row):
                if key != '.':
                    self.d.point(self.xy(x+i, y+j), fill=(0,0,0,0) if key == "-" else RGB[key])
