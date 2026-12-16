"""Loop a selection from the exact shipped atlas on three presentation stages."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

root=Path(__file__).resolve().parents[1]
data=json.loads((root/'app/sprites/frames.json').read_text())
atlas=Image.open(root/'app/sprites/atlas.png')
frames=[]
for i in range(len(data['frames'])):
    x,y=i%10*96,i//10*96
    frames.append(atlas.crop((x,y,x+96,y+96)))

def cue(state, t):
    track=data['states'][state]['frames']
    t=t%sum(ms for i,ms in track)
    for frame,ms in track:
        if t<ms: return frames[frame]
        t-=ms

def stage(t):
    bg=Image.new('RGB',(316,108),'#ebebf6')
    d=ImageDraw.Draw(bg)
    for x in (54,158,262):
        for dy,r in enumerate([11,16,18,15,9]):
            d.line((x-r,98+dy,x+r,98+dy),fill='#d3d5e7')
    first=cue('idle',t)
    for time,name in [(900,'blink'),(1660,'hair'),(3680,'smile'),(6350,'blink')]:
        if 0<=t-time<sum(ms for _,ms in data['states'][name]['frames']):
            first=cue(name,t-time)
    for x,art in [(54,first),(158,cue('read',t+3450)),(262,cue('tea',t))]:
        bg.paste(art,(x-48,6),art)
    return bg.resize((948,324),Image.Resampling.NEAREST)

images=[stage(t) for t in range(0,6400,50)]
images[0].save(root/'docs/yukino.gif',save_all=True,append_images=images[1:],duration=50,
               loop=0,optimize=True,disposal=1)

# Close-up of a full stride. Round cumulative time to GIF's 10 ms clock.
profile=[]
durations=[]
elapsed=0
for name in ('walk','walk','run','run','walk'):
    for idx,ms in data['states'][name]['frames']:
        canvas=Image.new('RGB',(96,104),'#ebebf6')
        canvas.paste(frames[idx],(0,4),frames[idx])
        profile.append(canvas.resize((384,416),Image.Resampling.NEAREST))
        durations.append(10*(round((elapsed+ms)/10)-round(elapsed/10)))
        elapsed+=ms
profile[0].save(root/'design/profile-motion.gif',save_all=True,append_images=profile[1:],
                duration=durations,loop=0,optimize=True,disposal=1)
