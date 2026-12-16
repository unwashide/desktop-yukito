"""Sobu school uniform studies and shoe silhouettes on the model grid."""

def stocking(p, light=True):
    # Left leg, knee just under the band
    p.stamp(38,66,
            '.00000000.',
            '.0rssssr0.',
            '.0suuuusr0',
            '..rvvvvur0',
            '..rvwwvur0',
            '..0uvvvur0',
            '..0aaaba00',
            '..0bbbbba0',
            '..0gWWWgf0',
            '..0abbbaa0',
            '..0bcbbba0',
            '..0bcbbba0',
            '..0acbbba0',
            '..0acbbaa0',
            '..0bcbbaa0',
            '..0bcbbaa0',
            '..0bbcba0.',
            '..0abbba0.',
            '..0abbba0.',
            '..0aabaa0.',
            '..0aabaa0.',
            '..0aaaaa0.')
    if not light:
        p.line('u',(41,69),(42,71))
        p.line('b',(42,77),(42,81))
        p.line('c',(43,79),(43,81))
        p.line('a',(41,83),(41,85))

def loafer(p):
    p.stamp(37,86,
        '....0000..',
        '...0xyyx00',
        '..0yzzxyx0',
        '..0xxxyyx0',
        '.0yzyyyxx0',
        '0yGyyyxx00',
        '0xxxxxx00.',
        '.000000...')

def shoes_and_socks(p, back=False):
    if back:
        for q in (p,p.mirror()):
            stocking(q)
            q.stamp(38,86,
                '..0aaaaa0.',
                '..0xxxxx0.',
                '.0yzyyyy0.',
                '.0yzyyyx0.',
                '.0yyxxxx0.',
                '.0xxxxxx0.',
                '.00000000.',
                '..0000000.')
        return
    stocking(p)
    loafer(p)
    q=p.mirror()
    stocking(q,False)
    q.stamp(38,86,
        '...00000.',
        '..0xyyx00',
        '..0yzyyx0',
        '.0xxxxyx0',
        '.0yyyyyx0',
        '.0yGyyxx0',
        '.0xxxxx00',
        '..00000..')

def skirt(p):
    # Each vertical column follows the angle of its pleat.
    p.stamp(33,58,
        '.....000000000000000000000.....',
        '....0aa0aaa0aaaaaaa0aaa0aa0....',
        '....0abbaaabbbbabbaaabbbba0....',
        '...0aiidRijeRijgRijRdeRiiia0...',
        '...0bifR2ieR2jgfRijRdfR2jia0...',
        '..0bjegRijfRijggRijRdfR2jija0..',
        '..0acdcR2adR2bedR2a2RcdR2bca0..',
        '.0aaedR12cdR2bedR2a2RcdR2baaa0.',
        '.0ijeR2ijfRijjggRijjRffR2jfij0.',
        '0ijgfR2jfgRijjggRijjRggfRijfgj0',
        '0000gf2igfRijjggRijjRggfRig0000',
        '....00000000000000000000000....')

def sleeve(p, light):
    p.fill('0',(40,41),(36,42),(34,44),(33,49),(33,53),(32,57),(32,60),
           (37,62),(39,57),(41,51),(42,45))
    p.fill('a',(39,42),(36,43),(35,45),(34,50),(34,54),(33,59),(36,60),
           (38,56),(40,49))
    p.fill('b',(39,42),(36,43),(35,46),(34,52),(37,51),(35,54),(38,53),(38,50))
    p.fill('b',(36,54),(33,57),(33,59),(35,59),(37,55))
    p.line('0',(38,46),(38,50),(37,52),(38,53),(37,54),(36,57))
    if light:
        p.line('d',(39,42),(36,43),(35,45))
        p.line('c',(36,44),(35,48),(35,51))
        p.line('c',(34,55),(33,58))
        p.line('c',(36,52),(35,53))
    p.line('c',(35,46),(34,51),(35,53))
    p.line('c',(34,54),(33,59))
    if light:
        p.line('d',(35,46),(34,50))
        p.dots('d',(34,54),(33,57))
    p.dots('f',(34,56),(34,58))
    p.stamp(31,59,
        '..00a0..',
        '.0ggf00.',
        '.0fWWf0.',
        '.0ruur0.',
        '.0rvvur0',
        '..ruvrr0',
        '...rrr0.')

def lapel(p):
    p.line('f',(42,41),(40,44),(42,44),(39,46),(42,49),(48,53))
    p.line('c',(42,42),(41,43),(44,44),(41,46),(43,48),(46,50))
    p.line('a',(43,42),(46,49),(48,52))
    p.line('g',(39,46),(41,48),(44,50))
    p.line('e',(37,59),(41,60),(46,61))
    p.line('g',(40,60),(45,61))
    p.line('a',(38,56),(42,55))
    p.line('c',(38,57),(41,56))

def ribbon(p):
    p.stamp(42,39,
        '..0fsrrrsf0..',
        '..fgvuuuugf..',
        '.fgWBuvuBWgf.',
        '.gWggBuBggWg.',
        '.gf.gWgWg.fg.',
        '...fgWWWgf...',
        '....ggWgg....',
        '....fgggf....',
        '.....fgf.....',
        '.....ef......')
    p.stamp(42,42,
        '.RRR.....RRR.',
        'RDCBRRRRRBCBR',
        'RCCBRDCRBBCCR',
        '.RBRRBBRRBBR.',
        '..RRBCRCBRR..',
        '...RCR.RCR...',
        '..RBC..RBC...',
        '..RC...RBC...',
        '..R....R.B...')

def jacket(p):
    for q,light in ((p,True),(p.mirror(),False)):
        sleeve(q,light)
    jacket_body(p)


def jacket_body(p):
    p.fill('0',(38,44),(41,41),(45,39),(51,39),(56,41),(59,44),(58,51),
           (57,53),(60,59),(59,60),(51,62),(48,61),(46,62),(36,60),(39,53),(38,49))
    p.fill('b',(39,44),(42,41),(45,40),(51,40),(56,42),(58,44),(57,50),
           (56,53),(59,59),(50,61),(48,60),(46,61),(37,59),(40,53),(39,50))
    p.fill('c',(40,44),(43,42),(42,48),(46,51),(39,48))
    p.fill('c',(40,53),(42,54),(40,55),(39,58),(43,60),(38,59))
    p.fill('a',(43,50),(40,49),(39,48),(40,52),(43,53),(41,51))
    p.fill('a',(57,48),(54,50),(50,52),(53,53),(56,52),(54,55),(58,58),(56,53))
    p.line('a',(53,58),(50,60),(48,58))
    p.line('a',(47,52),(47,58),(45,60))
    p.line('g',(48,52),(48,57),(47,61))
    p.line('f',(48,57),(50,61))
    p.line('e',(47,60),(48,59),(49,61))
    for q in (p,p.mirror()):
        lapel(q)
    p.dots('W',(49,53),(49,56))
    p.dots('e',(49,54),(49,57))
    ribbon(p)
    p.stamp(43,40,'WguvvvugW','gWBuBuBWg')
    p.stamp(47,47,'.W.','.g.','fW.','ggf','.e.')
    p.dots('W',(41,43),(55,43),(48,53),(48,56))

def heel_side(p):
    p.stamp(34,86,
        '......0aaab0.',
        '.....0xyyyy0.',
        '....0yyzxyyx0',
        '..00yzxxxyyx0',
        '.0yzyyyyxxxx0',
        '0yGyyyxxxxxx0',
        '0xxxxxx000000',
        '.000000..000.')

def three_quarter_uniform(p):
    q=p.shift(0,-1)
    stocking(q)
    heel_side(q)
    q=p.mirror(95)
    stocking(q, False)
    loafer(p.shift(9))
    skirt(p.shift(-1))
    p.fill('0',(41,40),(49,39),(56,41),(59,44),(58,52),(56,54),
           (58,59),(48,62),(41,62),(35,60),(36,54),(35,50),(36,45),(38,42))
    p.fill('b',(42,40),(49,40),(55,42),(58,44),(56,50),(55,54),
           (57,59),(48,61),(41,61),(36,59),(37,54),(36,51),(37,45))
    p.fill('c',(38,44),(42,42),(40,46),(40,52),(37,54),(36,50))
    p.fill('a',(53,45),(54,54),(56,59),(51,60),(48,56),(44,54),(51,53),(48,52))
    p.line('a',(37,50),(38,53),(41,54))
    p.line('a',(45,57),(50,56))
    p.line('c',(45,58),(50,57))
    p.line('c',(38,54),(37,59))
    p.line('g',(36,59),(40,61),(41,57),(41,52))
    p.line('g',(41,57),(43,61),(48,61),(56,59))
    p.line('f',(47,41),(51,44),(49,45),(51,46),(43,52),(41,53))
    p.line('W',(51,46),(46,50))
    p.line('c',(46,42),(49,44),(47,45),(49,46),(44,50))
    p.line('g',(40,41),(37,44),(38,45),(36,46),(38,50),(41,53))
    p.line('e',(43,46),(41,52))
    p.dots('W',(42,54),(42,57))
    ribbon(p.shift(-5))
    # Bent sleeve follows the forearm behind her back.
    p.fill('0',(53,42),(57,42),(60,45),(63,52),(63,55),(60,59),(57,61),(55,58),
           (56,54),(54,51),(52,46))
    p.fill('b',(54,43),(57,43),(59,45),(62,52),(62,55),(58,59),(56,58),
           (57,54),(55,51),(53,46))
    p.fill('c',(54,44),(57,44),(60,51),(57,50))
    p.fill('a',(56,49),(58,52),(61,53),(59,54),(60,55),(56,58),(57,54))
    p.line('d',(57,43),(59,46),(60,49))
    p.line('c',(62,53),(62,55),(59,58))
    p.line('a',(55,51),(59,52))
    p.dots('f',(61,54),(60,56))
    p.dots('d',(59,57))


def side_uniform(p):
    # The far shoe rests one pixel higher.
    far = p.shift(-2,-1)
    stocking(far,False)
    heel_side(far)
    near = p.shift(6)
    stocking(near)
    heel_side(near)
    side_body(p)
    side_sleeve(p)


def side_body(p):
    p.stamp(35,58,
        '....00000000000000......',
        '...0bab0abaaaaba0a00....',
        '...0aabaabaadaabaaba0...',
        '...0feR2jfR2igR2ifRj0...',
        '..0bfR2igfRjjgR2ifR2i0..',
        '..0jgR2jgfRjjgRijgfRj0..',
        '.0bdR1bcdR2bedR2acdRb20.',
        '.0bdR1bcdR2bedR2acdRb20.',
        '0ifR2ijfR2ijggRijjgR2jf0',
        '0igR2jfgRijjggRijjgR2jg0',
        '00gR2jgfRijjggRijjgR2000',
        '..0000000000000000000...')
    p.fill('0',(41,40),(50,39),(54,42),(55,55),(57,59),(46,62),(38,61),
           (39,54),(36,50),(37,46))
    p.fill('b',(42,40),(48,40),(53,43),(54,55),(56,59),(46,61),(39,60),
           (40,54),(37,50),(38,46))
    p.fill('a',(37,50),(42,50),(48,48),(49,54),(53,59),(44,60),(43,56))
    p.fill('c',(39,45),(42,44),(43,49),(39,51),(37,50))
    p.line('g',(39,60),(46,61),(55,59))
    p.line('g',(40,42),(43,44),(41,45),(43,46),(38,50))
    p.line('c',(41,54),(40,58))
    p.line('a',(40,57),(43,56))
    p.stamp(34,39,
        '.......0suuur',
        '......0Wuvvr0',
        '.....0gWfggr0',
        '...RRgfWfgf0.',
        '..RCRBCRfg0..',
        '.RBRCDCRge0..',
        '.RRRBBRff0...',
        '..RCRR0......',
        '.RBC0........',
        '.RCR.........',
        'RCR..........',
        'R0...........')


def side_sleeve(p):
    p.fill('0',(47,42),(51,42),(54,46),(54,52),(53,55),(53,60),
           (51,62),(45,61),(46,53),(45,50),(45,46))
    p.fill('a',(47,43),(51,43),(53,46),(53,52),(52,55),(52,60),
           (46,60),(47,53),(46,50),(46,46))
    p.fill('b',(47,43),(51,43),(52,47),(52,51),(49,52),
           (52,53),(49,54),(51,55),(49,59),(46,59),(47,53),(46,49))
    p.line('c',(50,43),(48,43),(46,46),(46,49))
    p.line('c',(47,54),(46,58))
    p.line('c',(47,51),(49,52))
    p.dots('d',(46,46),(46,47),(47,53),(46,57))
    p.dots('f',(51,57),(51,59))
    p.stamp(44,60,
        '..0000000',
        '.0gggff0.',
        '.0fWWgf0.',
        '.0ruus0..',
        '.0svvs0..',
        '.0uvru0..',
        '..rusr0..',
        '...rr0...')
