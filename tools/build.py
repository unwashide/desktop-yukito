"""Build the texture, cue sheet and exact input regions. No Python at runtime."""
from pathlib import Path
import json
import re
from PIL import Image, ImageDraw
from poses import ROOT, RGB, front, stride
from studies import three_quarter, profile
from sheet import font

OUT = ROOT/'app'/'sprites'


def masks(pic):
    # Run lengths are coalesced vertically only if the endpoints match.
    # Scan alpha bytes directly. Per-pixel RGBA reads dominate large sheets.
    alpha = pic.getchannel('A').tobytes()
    run = re.compile(rb'[^\x00]+')
    rects=[]
    prev={}
    for y in range(pic.height):
        spans={}
        row = alpha[y*pic.width:(y+1)*pic.width]
        for match in run.finditer(row):
            left, right = key = match.span()
            if key in prev:
                r=prev[key]
                r[3]+=1
            else:
                r=[left,y,right-left,1]
                rects.append(r)
            spans[key]=r
        prev=spans
    return rects


def motion(front=front, stride=stride, three_quarter=three_quarter, profile=profile):
    # Each frame has a duration in ms. Holds are timed, never busy-looped.
    states={}
    def cue(key, frames, loop=False, anchor=94):
        states[key]=(loop,anchor,frames)
    def pose(ms, *a, **kw):
        return ms,front(*a,**kw)
    base=pose(1800)
    half=pose(55,'half')
    shut=pose(93,'rest')
    # Shorter inhale, longer release, easing into both ends. Reuse the same
    # drawings in reverse so there is no discontinuity at the loop boundary.
    breath = [base[1]] + [front(action='breathe', phase=i) for i in range(1,9)]
    inhale = [520,290,220,190,180,170,180,200]
    exhale = [370,280,230,220,230,260,310,430]
    cue('idle',list(zip(inhale+exhale, breath+breath[-2:0:-1], strict=True)),True)
    cue('blink',[half,shut,half])
    cue('left',[pose(1650,'left')])
    cue('right',[pose(1650,'glance')])
    cue('turn',[(95,three_quarter()),(85,profile())])
    cue('stop',[(100,profile()),(120,three_quarter())])
    for name,fast,ms in [('walk',False,88),('run',True,54)]:
        cue(name,[(ms,stride(i,fast)) for i in range(12)],True)
    cue('sit',[pose(ms,m,lift,sw,'sit',swing=d) for ms,m,lift,sw,d in [
        (1300,'calm',0,0,0),(240,'calm',0,1,1),(600,'glance',-1,1,2),
        (260,'glance',-1,0,1),(1000,'calm',0,0,0),(120,'rest',0,-1,-1),
        (740,'calm',0,-1,-2),(230,'calm',0,0,-1)]],True,68)
    cue('sleep',[pose(ms,'rest',lift,sw,'sleep') for ms,lift,sw in [
        (2400,4,1),(1400,3,0),(900,3,-1),(1100,4,0)]],True,81)
    cue('jump',[pose(90,'calm',0,sw,'jump',k,d) for sw,k,d in [(1,1,1),(3,4,2),(4,6,2),(3,7,1)]])
    cue('fall',[pose(120,'calm',0,sw,'fall',k,d) for sw,k,d in [(3,7,1),(2,8,2),(4,9,2),(5,8,1)]],True)
    cue('drag',[pose(360,'skeptical',0,sw,'drag',2,d) for sw,d in [(-2,-1),(1,0),(2,1),(0,0)]],True)
    cue('land',[pose(ms,m,h,s,'land') for ms,m,h,s in [
        (60,'half',3,3),(85,'rest',5,1),(70,'half',3,-1),(80,'calm',1,-1),(90,'calm',0,0)]])
    cue('crouch',[pose(75,lift=1),pose(90,lift=3,sway=-1)])
    cue('annoyed',[pose(230,'skeptical'),pose(1400,'annoyed'),half,shut,half])
    cue('smile',[pose(190,'glance'),pose(1250,'smile',-1),pose(550,'smile')])
    cue('arms',[pose(ms,m,0,0,'arms',k) for ms,m,k in [
        (90,'calm',2),(90,'calm',6),(110,'skeptical',11),(1850,'skeptical',16),
        (130,'rest',16),(1750,'annoyed',16),(130,'calm',11),(90,'calm',6),(90,'calm',2)]])
    cue('hair',[pose(ms,'rest' if i in (4,5) else 'glance',0,sw,'hair',i)
                for i,(ms,sw) in enumerate([(110,0),(100,0),(110,-1),(130,-2),(220,-2),
                                             (170,-1),(185,0),(145,1),(140,1)])])
    opening=[pose(95,'down',0,0,'read',depth,0) for depth in (8,5,3)]
    cue('openBook',opening)
    cue('closeBook',opening[::-1])
    bend=[pose(ms,m,h,sw,'land') for ms,m,h,sw in
          [(75,'calm',1,0),(85,'half',3,1),(85,'rest',5,1)]]
    cue('bend',bend)
    cue('stand',bend[::-1])
    cue('read',[pose(ms,m,0,0,'read',h,k) for ms,h,k,m in [
        (2200,1,0,'down'),(2700,0,0,'down'),(135,0,0,'rest'),(2300,0,0,'down'),
        *[(108,0,k,'down') for k in range(1,7)],(4000,1,0,'down')]],True)
    cue('tea',[pose(ms,m,0,0,'tea',level,k) for ms,m,level,k in [
        (1150,'calm',10,1),(700,'down',10,2),(170,'down',7,3),(150,'half',4,0),
        (150,'rest',1,0),(1500,'rest',-1,0),(240,'rest',1,0),(200,'half',4,0),
        (190,'calm',7,1),(500,'calm',10,2),(1500,'smile',10,3)]])
    return states


def build():
    out={'size':96,'columns':10,'frames':[],'states':{}}
    ids={}
    pics=[]
    for name,(loop,anchor,frames) in motion().items():
        cues=[]
        for ms,pic in frames:
            assert pic.size==(96,96) and pic.getbbox()[2] < 96
            assert all(rgba in RGB.values() or rgba[3]==0 for count,rgba in pic.getcolors())
            key=pic.tobytes()
            if key not in ids:
                ids[key]=len(pics)
                pics.append(pic)
                out['frames'].append(masks(pic))
            cues.append([ids[key],ms])
        out['states'][name]={'loop':loop,'anchor':anchor,'frames':cues}
    texture=Image.new('RGBA',(960,96*((len(pics)+9)//10)))
    for i,pic in enumerate(pics):
        texture.paste(pic,(i%10*96,i//10*96))
    OUT.mkdir(parents=True,exist_ok=True)
    texture.save(OUT/'atlas.png', optimize=True)
    # Pre-render the fixed title, so opening a menu need not load a CJK font collection.
    mark=Image.new('RGBA',(140,36))
    ImageDraw.Draw(mark).text((70,17),'雪ノ下 雪乃',font=font('Noto Sans CJK JP',26),
                              anchor='mm',fill='#cbbbee')
    mark.save(OUT/'signature.png',optimize=True)
    (OUT/'frames.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
    print(len(out['states']), 'states,', len(pics), 'unique drawings, max region count',max(map(len,out['frames'])))


if __name__=='__main__':
    build()
