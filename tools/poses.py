"""Pixel art layers. The approved artwork supplies the face, clothes and palette."""
import sys
from math import hypot, pi, sin, cos
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'design'))
from drawing import Pen, RGB
from studies import long_hair, lock
from portrait import portrait
from turn import in_profile, profile_collar, profile_hair, profile_lock
from uniform import skirt, shoes_and_socks, jacket_body, sleeve, side_body, heel_side


def layer(p, draw, offset):
    """Place individual rows of a drawn layer on the integer pixel grid."""
    ink = Pen()
    draw(ink)
    for y in range(96):
        x, dy = offset(y)
        p.im.alpha_composite(ink.im.crop((0, y, 96, y+1)), (round(x), y+round(dy)))


def limb(p, start, end, widths, tones, *, trim=None):
    # Tapered, lit cross sections along the anatomical segment. Integer centreline.
    x, y = start
    dx, dy = end[0]-x, end[1]-y
    length = max(1, hypot(dx, dy))
    nx, ny = dy/length, -dx/length
    if nx < 0:
        nx, ny = -nx, -ny
    count = max(2, round(length * 3))
    for i in range(count+1):
        t = i/count
        k = min(len(widths)-2, int(t*(len(widths)-1)))
        w = widths[k] + (widths[k+1]-widths[k])*(t*(len(widths)-1)-k)
        colors = tones if trim is None else trim(t, tones)
        # Draw from dark to light so adjacent cross sections meet without cracks.
        def point(r):
            return round(x+dx*t+nx*r), round(y+dy*t+ny*r)
        for c,lo,hi in zip(colors,(-1,-.71,-.64,-.64),(1,.71,.37,-.45)):
            p.line(c, point(w*lo), point(w*hi))


def arm(p, shoulder, elbow, wrist, hand=None, far=False):
    shades = '0aac' if far else '0abc'
    limb(p, shoulder, elbow, (2.9,3.7,3.2,3), shades)
    limb(p, elbow, wrist, (3.1,3.5,3.1,3.0), shades,
         trim=lambda t,c: '0efg' if t>.82 else c)
    ex, ey = elbow
    p.line('a',(ex-1,ey+1),(ex+2,ey-1))
    p.dots('c',(ex-1,ey))
    wx, wy = wrist
    p.dots('f',(wx+1,wy-3))
    if hand is not None:
        limb(p,wrist,hand,(1.7,2.2,1.5),'rsuv')
        x,y=hand
        p.line('r',(x-1,y+1),(x+1,y+1))
        p.dots('v',(x,y))


def closed(p, half):
    for q in (p,p.mirror()):
        if half:
            q.stamp(35,23,'ruuvuu..','uuruvvv.','rrxxrrv.',
                    '00000000','r0011110','uWijiijv','vw1jkk1w','wwriiiw.')
            q.dots('W',(40,28))
        else:
            q.stamp(35,25,'vvuvvv..','vvvvvvu.','0rvvvuv.','r0000000','vussssww','vvwwwvww')


def head(p, mood):
    portrait(p, mood if mood not in ('half','down','left') else 'calm')
    if mood in ('rest','half'):
        closed(p,mood=='half')
    if mood=='left':
        for q,dx in ((p,-1),(p.mirror(),1)):
            q.stamp(37,25,'ffggggg.','gggggggv','WWWWWWWv','WWWWWWwv','vwwwwwvw','vvvvvvvw')
            q.stamp(38+dx,25,'iWW00i','iW001i','ii00ii','ijjjgi','1jkkj1','.iii..')
    if mood=='down':
        for q in (p,p.mirror()):
            q.stamp(36,24,'uuuvuv..','0000000.','00111101','giiWW1iv',
                    'Wji00jiu','w1ijji1w','wvijkivw')
        p.line('r',(47,35),(49,35))
    p.stamp(42,39,'..0.......0..','fgfsuuuuusfgf','gWgBvuuuBgWWg','gWW.RvuR..gWg')


def book(p, level, page):
    q = p.shift(0,level)
    for side in (q,q.mirror()):
        side.stamp(33,48,
            '....gggggg......',
            '..ffWWWWWWggg...',
            '.gWWggggWWWWWgg.',
            '0111fffggggggWWg',
            '0jkjjii111ffgggf',
            '0jiijjjjjii111ii',
            '0iijiiiiijjjjjii',
            '0ijiiiiiiiiiiij1',
            '0ijiiGiGiiiiijj1',
            '0ijiiiGiiiiiijj1',
            '0ijiiGiGiiiiijj1',
            '0ijiiiiiiiiiijj1',
            '0jjjjiiiiiiiijj1',
            '01111ijjjjjjijj1',
            '.....0111111jjj1',
            '............0111')
    q.line('0',(48,53),(48,63))
    q.line('G',(49,54),(49,62))
    q.stamp(51,62,'CC','BC','BR','R.')
    if page:
        x = (60,56,51,46,41,37)[page-1]
        y = (49,46,43,44,46,49)[page-1]
        q.fill('e',(48,51),(x,y),(x,55),(48,60))
        q.fill('W',(48,52),(x,y+1),(x,54),(48,59))
        q.line('f',(x,y),(x,54))
    for side in (q,q.mirror()):
        side.stamp(32,56,'..rrr.','.ruvur','0uvrr.','ruvuur','0ruur.','.0rr..')


def cup(p, level, steam):
    q=p.shift(0,level)
    q.stamp(41,37,
        '...ffggggggff...',
        '..gxyyyyyyyyxg..',
        '..fWgggggggWfffg',
        '..egWWWWWWggf..g',
        '..egWjjjjjWgf..f',
        '...fgWWjWWgf..gf',
        '...egWjjjWgfggf.',
        '....fgWWWgf.....',
        '....effffff.....',
        '..fggggggggggf..',
        '...eeffffffee...')
    q.stamp(52,41,'..rrr','.rvvu','rurrr','ruvu.','.rrr.')
    q.stamp(40,45,'..rrr.','.ruvvr','ruuvuu','rruuuu','..rrrr')
    if steam:
        bend = [0,1,0,-1][steam%4]
        q.line('f',(50,35),(51+bend,33),(50+bend,31))
        q.line('g',(48,33),(47+bend,31),(48,29))
        q.dots('W',(49+bend,28))


def seat_legs(p, swing, sleeping):
    for side,d in ((p,swing),(p.mirror(),-swing)):
        if sleeping:
            limb(side,(43,65),(35,71),(4,5,4),'0ruv')
            limb(side,(35,71),(45,77),(4,4,3),'0abc',
                 trim=lambda t,c:'0fgW' if .13<t<.27 else c)
            side.stamp(41,74,'...00000.','..0zyxyx0','.0yyxxyx0',
                       '0yzyyyyx0','0yyyyyxx0','0xxxxxx0.','.000000..')
        else:
            limb(side,(42,65),(42,71),(4,4,3.5),'0ruv')
            limb(side,(42,70),(42+d,85),(3.9,4,3.3,2.8),'0abc',
                 trim=lambda t,c:'0fgW' if .13<t<.23 else c)
            side.stamp(38+d,84,'..0aaaa00','..0xyyyx0','.0yyzxyx0','.0xxxyyx0',
                       '0yzyyyxx0','0xxxxxx0.','.000000..')


def breathe(p, depth):
    # The ribbon catches the light as the lapels open. Keep both hands and
    # the chin on the same pixels throughout this small motion.
    for q in (p,p.mirror()):
        if depth >= 1:
            q.dots('c',(40,49),(41,50))
        if depth >= 2:
            q.dots('b',(38,47),(38,48))
            q.dots('0',(37,47),(37,48))
        if depth >= 3:
            q.line('g',(39,46),(42,49))
            q.dots('c',(41,48),(42,48))
        if depth >= 4:
            q.dots('c',(38,45),(38,46),(39,49))
            q.dots('0',(37,45),(37,46))
        if depth >= 5:
            q.dots('f',(40,43),(39,44),(39,45))
        if depth >= 6:
            q.stamp(42,42,'RCCR','BDCB','BCCB')
        if depth >= 7:
            q.dots('b',(38,44),(39,43))
            q.dots('c',(38,42))
        if depth >= 8:
            q.dots('D',(44,43),(43,43))


def front(mood='calm', lift=0, sway=0, action='', phase=0, swing=0):
    p=Pen()
    seated = action in ('sit','sleep')
    airborne = action in ('jump','fall','drag')
    hem = min(4, max(0,lift-1))
    # Separate hair and bow layers react later than the head.
    def hair(q):
        long_hair(q)
        long_hair(q.mirror(),False)
    layer(p,hair,lambda y: (sway*max(0,y-34)/29, lift))
    if seated:
        seat_legs(p,swing,action=='sleep')
    elif airborne:
        for side,d in ((p,1),(p.mirror(),-1)):
            x=42-d*swing
            ankle=88-(4 if action=='jump' and d==1 else 0)
            limb(side,(43,66),(42,73),(4,4,3.5),'0ruv')
            limb(side,(42,72),(x,ankle),(3.9,4,3,2.8),'0abc',
                 trim=lambda t,c:'0fgW' if .1<t<.2 else c)
            side.stamp(x-4,ankle-1,'..0aaax0','.0xyyyy0','.0xxxyx0','0yzyyyx0','0yyyyxx0','0xxxxx0.','.00000..')
    else:
        shoes_and_socks(p)
    layer(p,skirt,lambda y:(sway*max(0,y-60)/34,hem))
    body=p.shift(0,lift)
    if action in ('','sit','land','hair','breathe'):
        sleeve(body,True)
        if action!='hair':
            sleeve(body.mirror(),False)
    jacket_body(body)
    if action == 'breathe':
        breathe(body,phase)
    if sway:
        body.line('B',(50,46),(51+round(sway/3),50))
    head(body,mood)
    def ribbons(q):
        lock(q)
        lock(q.mirror(),False)
    layer(p,ribbons,lambda y:(sway*max(0,y-38)/25,lift))
    if action=='arms':
        arm(body,(37,46),(34,56),(37+phase,59-phase//3),(40+phase,58-phase//3))
        arm(body.mirror(),(37,46),(35,57),(37+phase,59-phase//5),(40+phase,58-phase//5))
    if action=='hair':
        wx,wy=[(62,59),(66,53),(68,44),(67,36),(65,32),(64,34),(64,38),(65,42),(66,48)][phase]
        arm(body,(59,46),(66+min(4,phase),max(43,wy//2+26)),(wx,wy),(wx-2,wy-3))
        body.stamp(wx-4,wy-5,'.rs.r','ruvuv','ruvuu','.ruur')
    if action=='read':
        for q in (body,body.mirror()):
            arm(q,(37,46),(32,55),(34,58+phase))
        book(body, phase, swing)
    if action=='tea':
        arm(body,(37,46),(34,55),(41,48+phase))
        arm(body.mirror(),(37,46),(34,54),(39,45+phase))
        cup(body,phase,swing)
    if action=='sleep':
        for q in (body,body.mirror()):
            arm(q,(37,46),(35,56),(45,56),(48,55))
        for q in (p,p.mirror()):
            q.stamp(30,66,'...0000.', '..0ddbb0','.0dccbbb','0ccbbbb0',
                    '0bbbaa00','0baaa0..','0aa00...','.00.....')
        body.stamp(43,54,'....rr...','..rruvrr.','.ruvvuuvr','rruvuruvr','.rrr.rrr.')
    if airborne:
        for q,sign in ((body,1),(body.mirror(),-1)):
            x=31-phase
            y=57-phase*2+sign*swing
            arm(q,(37,46),(32-phase//2,49-phase//2),(x,y),(x-2,y+(3 if y>47 else -3)))
    return p.im


# Leftward travel. A sole advances to the right by the distance the body
# travels to the left on each planted frame. The other leg is half a cycle late.
WALK = [(39,86,40,74),(42,86,41,75),(45,86,43,75),(48,86,45,74),
        (51,86,46,74),(54,86,48,74),(57,86,49,74),(58,84,48,75),
        (55,82,45,74),(49,81,41,73),(43,82,39,73),(39,84,38,73)]
RUN = [(36,86,39,74),(41,86,39,75),(46,86,41,76),(51,86,44,75),
       (56,86,48,74),(61,83,51,73),(64,79,53,71),(63,75,51,70),
       (57,74,44,71),(48,77,38,71),(40,80,35,70),(36,83,36,72)]


def stride(idx, running=False):
    p=Pen()
    phase=2*pi*idx/12
    lift=([1,2,3,2,0,-1] if running else [1,2,2,1,0,-1])[idx%6]
    wind=round(2+sin(phase*2-.8)*2)+(6 if running else 0)
    tilt=-3 if running else 0
    head_x = tilt + int(running)
    hip=lift+63
    def tail(q):
        q.fill('0',(37,30),(58,28),(52,54),(36,56),(33,52),(36,42))
        q.line('1',(36,43),(33,48),(33,51))

    layer(p,tail,lambda y:(head_x+wind*max(0,y-35)/22,lift-max(0,y-40)*(wind/38)))
    def draw_leg(index, far):
        x,y,kx,ky=(RUN if running else WALK)[index]
        shades='0aab' if far else '0abc'
        limb(p,(47,hip),(kx,ky),(4,4.5,3.6),'0rsu' if far else '0ruv')
        limb(p,(kx,ky-2),(x,y+1),(3.6,3.8,3.3,2.9),shades,
             trim=lambda t,c: ('0efg' if far else '0fgW') if .11<t<.22 else c)
        if index in (6,7,8) and running:
            p.stamp(x-3,y-3,'..00000.','.0yzyyx0','0yyyxyx0','0zyxxyx0',
                    '0yyxyx00','0xyxx0..','0xxx0...','.000....')
        else:
            heel_side(p.shift(x-43,y-86))
    def draw_arm(d,far):
        t=cos(phase)*d
        sx=48+tilt
        ex=sx+round(t*(10 if running else 6))
        ey=53+lift-round(abs(t)*2)
        wx=ex+round(4*t)-(7 if running else 2)
        wy=ey+(1 if running else 6)-round(abs(t)*2)
        arm(p,(sx,44+lift),(ex,ey),(wx,wy),(wx-(3 if running else 1),wy+(0 if running else 3)),far)
    draw_leg((idx+6)%12,True)
    draw_arm(-1,True)
    draw_leg(idx,False)
    layer(p,side_body,lambda y:(tilt*min(1,max(0,65-y)/20)+wind*max(0,y-60)/24,lift))
    q=p.shift(head_x,lift)
    in_profile(q)
    layer(p,profile_hair,lambda y:(head_x+wind*max(0,y-35)/22,lift-max(0,y-40)*(wind/38)))
    profile_collar(q)
    draw_arm(1,False)
    # Keep the neckline and bow attached to the cheek in the running cycle.
    layer(p,profile_lock,
          lambda y:(head_x+wind*max(0,y-40)/24,lift))
    return p.im
