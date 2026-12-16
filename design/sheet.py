"""Rebuild the static, 6x character study with Python and Pillow."""
from pathlib import Path
from subprocess import run

from PIL import Image, ImageDraw, ImageFont

from drawing import RGB
from studies import back, front, profile, three_quarter

HERE = Path(__file__).resolve().parent
PAPER = '#f4f4fb'
BAND = '#e3e5f3'
INK = '#222942'
GRAY = '#575d78'
RULE = '#c5c9dd'
ACCENT = '#90203e'
WIDTH = 1800
SCALE = 6
VIEWS = ('Анфас', 'Три четверти', 'Профиль', 'Со спины')
EXPRESSIONS = (
    ('glance', 'Взгляд в сторону'),
    ('skeptical', 'Скепсис'),
    ('annoyed', 'Недовольство'),
    ('smile', 'Лёгкая улыбка'),
    ('rest', 'Покой'),
)


def font(family, size, weight=500):
    path = run(['fc-match','-f','%{file}',family], capture_output=True,
               check=True, text=True).stdout
    face = ImageFont.truetype(path, size)
    try:
        axes = face.get_variation_axes()
    except OSError:
        return face
    face.set_variation_by_axes([weight if a['name']==b'Weight' else a['default'] for a in axes])
    return face


def scaled(image, scale=SCALE):
    return image.resize((image.width*scale, image.height*scale), Image.Resampling.NEAREST)


def snowflake(d, x, y, unit):
    # Pixel branches rotate around the centre of a 17 x 17 snowflake.
    for a,b in [(0,8),(0,7),(0,6),(0,5),(0,4),(0,3),(0,2),(1,5),(2,6),
                (2,2),(3,3),(4,4),(5,5),(5,3),(6,3),(1,2)]:
        for i,j in ((a,b),(b,a)):
            for u,v in ((i,j),(-i,j),(i,-j),(-i,-j)):
                x1,y1 = x+unit*u,y+unit*v
                d.rectangle((x1,y1,x1+unit-1,y1+unit-1), fill='#646f9e')
    d.rectangle((x-unit,y-unit,x+2*unit-1,y+2*unit-1),fill=ACCENT)


def masthead(d):
    snowflake(d, 92, 69, 4)
    title = font('Onest', 54, 670)
    d.text((154,68),'Юкино Юкиносита',INK,font=title,anchor='lm')
    jp = font('Noto Sans CJK JP:style=Medium', 31)
    x = round(154+d.textlength('Юкино Юкиносита',font=title))+36
    d.line((x,51,x,91),fill=RULE,width=2)
    if jp.getmask('雪').getbbox() and bytes(jp.getmask('雪')) != bytes(jp.getmask('乃')):
        d.text((x+32,72),'雪ノ下 雪乃',GRAY,font=jp,anchor='lm')
    ramps = ('0123456','ijk','abcde','fgW','rstuvw','RBCD','xyzG')
    x = WIDTH-60-32*19-6*9
    d.text((x,50),'96 × 96 px',INK,font=font('Onest',23,610),anchor='lm')
    d.text((x+331,50),'32 цвета',INK,font=font('Onest',23,610),anchor='mm')
    d.text((WIDTH-60,50),'Масштаб 6×',INK,font=font('Onest',23,610),anchor='rm')
    for group in ramps:
        for c in group:
            d.rectangle((x,80,x+18,101),fill=RGB[c])
            x += 19
        x += 9
    d.line((60,138,WIDTH-60,138),fill=RULE,width=2)
    d.line((60,138,126,138),fill=ACCENT,width=3)


def place(image, art, x, y, top=0, bottom=96):
    # Crop only the empty side margins for the presentation sheet.
    piece = scaled(art.crop((14,top,83,bottom)))
    image.paste(piece,(x-34*SCALE-SCALE//2,y),piece)


def board(views, expressions):
    result = Image.new('RGB',(WIDTH,1248),PAPER)
    d = ImageDraw.Draw(result)
    masthead(d)
    label = font('Onest',27,570)
    small = font('Onest',25,530)
    for i,(name,view) in enumerate(zip(VIEWS,views,strict=True)):
        x = 270 + i*420
        for j,w in enumerate((63,90,104,93,62)):
            d.rectangle((x-w,738+j*4,x+w-1,741+j*4),fill='#dbddee')
        place(result,view,x,180)
        d.text((x,796),name,INK,font=label,anchor='mm')
    d.rectangle((0,848,WIDTH,result.height),fill=BAND)
    d.line((0,848,WIDTH,848),fill=RULE,width=2)
    for i,((_,name),pic) in enumerate(zip(EXPRESSIONS,expressions,strict=True)):
        x = 228 + i*336
        place(result,pic,x,884,bottom=46)
        d.line((x-140,1160,x+140,1160),fill='#afb5d2',width=2)
        d.text((x,1198),name,INK,font=small,anchor='mm')
    return result


def validate(artwork):
    colors=set()
    for index,pic in enumerate(artwork):
        assert pic.mode=='RGBA' and pic.size==(96,96)
        colors.update(color for count,color in pic.getcolors())
        left, top, right, bottom = pic.getbbox()
        assert (top,bottom) == (1,94), 'Check crown and sole alignment'
        assert left>=14 and right<=83, 'Art would be clipped in the sheet'
    assert colors == set(RGB.values()) | {(0,0,0,0)}


def main():
    views = [front(),three_quarter(),profile(),back()]
    expressions = [front(mood) for mood,_ in EXPRESSIONS]
    validate(views+expressions)
    sheet = board(views,expressions)
    sheet.save(HERE/'yukino-design.png',optimize=True)
    transparent = Image.new('RGBA',(96*len(views),96))
    for i,art in enumerate(views):
        transparent.paste(art,(i*96,0))
    transparent.save(HERE/'yukino-views.png',optimize=True)
    dark = Image.new('RGB',(768,224),'#191922')
    enlarged = scaled(transparent,2)
    dark.paste(enlarged,(0,16),enlarged)
    dark.save(HERE/'yukino-dark-2x.png',optimize=True)


if __name__ == '__main__':
    main()
