import json
import sys
from hashlib import sha256
from math import ceil
from pathlib import Path
from PIL import Image, ImageChops

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app/ipc'))
from bridge import summarize

data = json.loads((root/'app/sprites/frames.json').read_text())
atlas = Image.open(root/'app/sprites/atlas.png')
assert set('idle blink walk run sit sleep jump fall land annoyed smile arms hair read tea'.split()) <= data['states'].keys()
assert len(atlas.getcolors()) == 33
views = Image.open(root/'design/yukino-views.png')
profile = views.crop((192,0,288,96))
states = data['states']
breath = [idx for idx, _ in states['idle']['frames']]
assert len(set(breath)) == 9 and breath[1:] == breath[:0:-1]
side = states['turn']['frames'][-1][0]
assert states['stop']['frames'][0][0] == side
stride_shift = {idx: offset for name, offset in [('walk',0),('run',-2)]
                for idx, _ in states[name]['frames']}
for n, areas in enumerate(data['frames']):
    x, y = n%10*96, n//10*96
    tile = atlas.crop((x,y,x+96,y+96))
    assert tile.getbbox()
    if n == 0:
        assert tile.tobytes() == views.crop((0,0,96,96)).tobytes()
    if n in breath:
        for box in ((0,0,96,40),(0,54,96,96)):
            assert tile.crop(box).tobytes() == views.crop(box).tobytes()
    if n == side:
        assert tile.tobytes() == profile.tobytes()
    if n in stride_shift:
        # Compare eyes, lips and chin relative to the moving crown.
        dx = stride_shift[n]
        dy = tile.getbbox()[1] - profile.getbbox()[1]
        face = tile.crop((27+dx,17+dy,44+dx,41+dy))
        assert face.tobytes() == profile.crop((27,17,44,41)).tobytes(), n
    for flip in (False,True):
        mask=Image.new('L',(96,96))
        for a,b,w,h in areas:
            left = 96-a-w if flip else a
            mask.paste(255,(left,b,left+w,b+h))
        alpha=tile.getchannel('A')
        if flip:
            alpha=alpha.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        assert mask.tobytes()==alpha.tobytes(),n
for state in data['states'].values():
    for idx,ms in state['frames']:
        assert 0<=idx<len(data['frames']) and ms>=40


def tiles(base, meta):
    size, columns = meta['size'], meta['columns']
    count = len(meta['frames'])
    if meta.get('individual'):
        assert len(list(base.glob('*.png')))==count
        for idx in range(count):
            with Image.open(base/f'{idx}.png') as frame:
                assert frame.size==(size,size)
                yield frame
        return
    with Image.open(base.with_suffix('.png')) as sheet:
        assert sheet.size == (size*columns, size*ceil(count/columns))
        for idx in range(count):
            x, y = idx%columns*size, idx//columns*size
            yield sheet.crop((x,y,x+size,y+size))


def check_anime(size):
    scale = size/96
    base = root/'app'/'sprites'/'anime'/(str(size) if size>=512 else f'{size//96}x')
    meta = json.loads(base.with_suffix('.json').read_text())
    assert meta['states'] == states
    assert len(meta['frames']) == len(data['frames'])
    assert meta['size']==size
    grounded = {idx for name, clip in states.items()
                if name not in ('run', 'jump', 'fall', 'drag', 'sleep', 'sit')
                for idx, _ in clip['frames']}
    sleeping = {idx for idx, _ in states['sleep']['frames']}
    seated = {idx for idx, _ in states['sit']['frames']}
    lap = None
    feet = set()
    unique = set()
    for idx, tile in enumerate(tiles(base,meta)):
        unique.add(sha256(tile.tobytes()).digest())
        alpha = tile.getchannel('A').point(lambda a: 255 if a else 0)
        left, top, right, bottom = alpha.getbbox()
        assert left >= 9*scale and right <= size-9*scale and top>0 and bottom<size
        if idx == breath[0]:
            resting = tile.copy()
        elif idx in breath:
            # Breathing is local to the lapels, shoulders and bow. Catch
            # whole-body jumps, even if the soles are still grounded.
            box = ImageChops.difference(resting.convert('RGB'),tile.convert('RGB')).getbbox()
            assert box and box[1] >= 18*scale and box[3] <= 39*scale, (size,idx,box)
            assert box[0] < 44*scale and box[2] > 52*scale, (size,idx,box)
        if idx in grounded:
            assert bottom == round(94*scale), (idx, bottom)
        if idx in sleeping:
            assert bottom == round(states['sleep']['anchor']*scale)
        if idx in seated:
            assert bottom > states['sit']['anchor']*scale
            if size >= 512:
                # Hands and skirt must stay on the ledge during the swing.
                anchor = states['sit']['anchor']
                box = tuple(round(v*scale) for v in (36,anchor-10,60,anchor))
                current = tile.crop(box).tobytes()
                if lap is None:
                    lap = current
                assert lap == current, (idx, 'lap moved')
                feet.add(alpha.crop((0,round(86*scale),size,size)).getbbox())
        for flip in (False,True):
            mask = Image.new('L', (size,size))
            for a,b,w,h in meta['frames'][idx]:
                assert 0<=a<a+w<=size and 0<=b<b+h<=size
                start = size-a-w if flip else a
                mask.paste(255,(start,b,start+w,b+h))
            target = alpha.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else alpha
            assert mask.tobytes()==target.tobytes(), (idx, size, flip)
        if size==1024:
            if idx==states['idle']['frames'][0][0]:
                calm=tile.convert('RGB')
            if idx in (states['left']['frames'][0][0],states['right']['frames'][0][0]):
                # Only the interiors of the two eyes change during a glance.
                change=ImageChops.difference(calm,tile.convert('RGB'))
                for box in ((475,136,503,158),(523,136,551,158)):
                    assert change.crop(box).getbbox()
                    change.paste(0,box)
                assert change.getbbox() is None, change.getbbox()
    assert len(unique)==len(meta['frames'])
    if size >= 512:
        assert len(feet) >= 5, 'Missing positions in the seated swing'
    print(f'Anime {size} px: {len(unique)} drawings, anchors, timing and mirrored masks OK')


for pixels in (96,192,288,512,768,1024):
    check_anime(pixels)

mon = dict(id=0, name='A', x=-800, y=140, activeWorkspace=dict(id=1))
win = dict(mapped=True, monitor=0, workspace=dict(id=1), at=[-720,500],size=[420,250],
           address='0xfe', fullscreen=2, title='do not include me')
s = summarize([mon],[win])[0]
assert s['blocked'] and 'title' not in s['windows'][0]
assert s['windows'][0]['x']==80 and s['windows'][0]['y']==360
assert not summarize([mon],[dict(win,fullscreen=1)])[0]['blocked']
for override in (dict(hidden=True),dict(mapped=False),dict(workspace=dict(id=2)),dict(monitor=1)):
    assert not summarize([mon],[dict(win,**override)])[0]['windows']
print('Approved art, timing, all alpha masks and Hyprland filters OK')
