"""Run the real QML layer on Wayland against isolated socket1/2 fixtures.

QtTest sends mouse events to our own window. No global cursor warp, client
dispatch or changes to real workspaces. Settings and IPC are private.
"""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess as sp
import tempfile
import threading
import time
from PIL import Image, ImageChops

ROOT=Path(__file__).resolve().parents[1]
TEST_HOOK="""
    TestEvent { id: ev }
    property int played: 0
    IpcHandler {
        target: "check"
        function click():void { ev.mouseClick(pet,96,50,Qt.RightButton,0,0) }
        function openChat():void { ev.mouseClick(panel,80,321,Qt.LeftButton,0,0) }
        function prompt():void { ev.mouseClick(chat.contentItem,394,56,Qt.LeftButton,0,0) }
        function save():void { ev.mouseClick(chat.contentItem,369,508,Qt.LeftButton,0,0) }
        function submit():void {
            for (let i=0; i<5; i++) {
                const sound = voice.notes.objectAt(i)
                sound.playingChanged.connect(() => { if (sound.playing) root.played++ })
            }
            ev.mouseClick(chat.contentItem,406,503,Qt.LeftButton,0,0)
        }
        function closeChat():void { ev.mouseClick(chat.contentItem,423,25,Qt.LeftButton,0,0) }
        function fill():void {
            const field = chat.editing ? "promptInput" : "messageInput"
            const items = [chat.contentItem]
            while (items.length) {
                const item = items.pop()
                if (item.objectName === field) {
                    item.text = chat.editing ? "Ты Юкино. Ответь на русском языке двумя предложениями."
                                             : "Какой чай ты любишь и почему?"
                    return
                }
                for (const child of item.children) items.push(child)
            }
        }
        function chatInfo():string {
            return JSON.stringify({ready:conversation.ready,editing:chat.editing, count:conversation.turns.count,
                phrase:bubble.phrase,tokens:conversation.tokens,speed:conversation.speed,
                status:conversation.status,answer:conversation.answer,
                played:root.played, sound:voice.notes.objectAt(0).status})
        }
        function captureChat():void {
            chat.contentItem.children[0].grabToImage(result => result.saveToFile(Quickshell.env("XDG_RUNTIME_DIR")+"/chat.png"))
        }
        function anime():void { ev.mouseClick(panel,panel.width-52,70,Qt.LeftButton,0,0) }
        function pixels():void { ev.mouseClick(panel,panel.width-124,70,Qt.LeftButton,0,0) }
        function maxSize():void { ev.mouseClick(panel,panel.width-35,112,Qt.LeftButton,0,0) }
        function mediumLarge():void { ev.mouseClick(panel,panel.width-73,112,Qt.LeftButton,0,0) }
        function large():void { ev.mouseClick(panel,panel.width-111,112,Qt.LeftButton,0,0) }
        function size():void { ev.mouseClick(panel,panel.width-149,112,Qt.LeftButton,0,0) }
        function small():void { ev.mouseClick(panel,panel.width-187,112,Qt.LeftButton,0,0) }
        function tiny():void { ev.mouseClick(panel,panel.width-225,112,Qt.LeftButton,0,0) }
        function flip():void { yuki.right=!yuki.right }
        function hold():void { anim.play("drag") }
        function falling():void { anim.play("fall") }
        function breathe():void { anim.play("idle") }
        function blinkOnExhale():bool {
            anim.play("idle")
            anim.index=anim.clip.frames.length-1
            anim.play("blink")
            return anim.blinkPending && anim.state==="idle"
        }
        function physics():void { ev.mouseClick(panel,panel.width-37,232,Qt.LeftButton,0,0) }
        function capture():void {
            pet.grabToImage(result => result.saveToFile(Quickshell.env("XDG_RUNTIME_DIR")+"/pet.png"))
        }
        function captureMenu():void {
            panel.grabToImage(result => result.saveToFile(Quickshell.env("XDG_RUNTIME_DIR")+"/menu.png"))
        }
        function drag():void {
            ev.mousePress(pet,96,70,Qt.LeftButton,0,0)
            ev.mouseMove(pet,78,-210,10,Qt.LeftButton,0)
            ev.mouseRelease(pet,96,70,Qt.LeftButton,0,0)
        }
        function sit():void { yuki.rest("sit",12000) }
        function leap():void { yuki.jumpTo(yuki.edges[1],win.width-310) }
        function run():void { yuki.walkTo(win.width-122,true) }
        function sprint():void { yuki.walkTo(yuki.bounds.left,true) }
        function speak():void { yuki.say() }
        function glance():void { yuki.cursor(yuki.center-120,yuki.feet-124) }
        function look():string { return JSON.stringify([panel.x,panel.y,panel.width,panel.height,yuki.center,yuki.feet,yuki.dragging]) }
    }
"""

def exercise(tmp):
    mon=json.loads(sp.check_output(['hyprctl','-j','monitors']))
    m=next(a for a in mon if a['focused'])
    w,h=(round(m[k]/m['scale']) for k in ('width','height'))
    window=dict(address='0xab',at=[m['x']+w-620,m['y']+h-228],size=[565,210],
                workspace=m['activeWorkspace'],monitor=m['id'],mapped=True,floating=True,fullscreen=0)
    data={'j/monitors':[m],'j/clients':[window],'j/cursorpos':{'x':-1000,'y':-1000}}
    def server(name):
        handle=socket.socket(socket.AF_UNIX)
        handle.bind(str(socks/name))
        handle.listen()
        return handle
    socks=tmp/'hypr'/'fixture'
    socks.mkdir(parents=True)
    rpc=server('.socket.sock')
    events=server('.socket2.sock')
    events.settimeout(5)
    def answers():
        while True:
            with rpc.accept()[0] as sock:
                key=sock.recv(128).decode()
                sock.sendall(json.dumps(data[key]).encode())
    threading.Thread(target=answers,daemon=True).start()
    app=tmp/'app'
    shutil.copytree(ROOT/'app',app)
    qml=app/'shell.qml'
    qml.write_text('import QtTest\n'+qml.read_text().replace('    IpcHandler {',TEST_HOOK+'    IpcHandler {',1))
    # Upgrade from a pre-anime settings file with non-default user choices.
    settings = tmp/'config/yukino-pet/settings.ini'
    settings.parent.mkdir(parents=True)
    settings.write_text('[General]\nmagnification=2\nactivity=2\nspeech=false\ngravity=true\n')
    env=dict(os.environ, QT_QUICK_BACKEND='software',XDG_CONFIG_HOME=str(tmp/'config'),XDG_DATA_HOME=str(tmp/'data'),
             PIPEWIRE_RUNTIME_DIR=os.environ["XDG_RUNTIME_DIR"],
             XDG_RUNTIME_DIR=str(tmp),HYPRLAND_INSTANCE_SIGNATURE='fixture',
             WAYLAND_DISPLAY=os.path.join(os.environ['XDG_RUNTIME_DIR'],os.environ['WAYLAND_DISPLAY']))
    base=['qs','--no-color','-p',str(app)]
    def call(method,target='check'):
        return sp.check_output(base+['ipc','call',target,method],env=env,timeout=3,text=True).strip()
    def status():
        return json.loads(call('status','pet'))
    def check(key,value):
        now=status()
        assert now[key]==value,(key,value,now)
    def event(txt):
        connection.sendall((txt+'\n').encode())
        time.sleep(.28)
    def capture(name):
        path = tmp/name
        call({'pet.png':'capture','chat.png':'captureChat','menu.png':'captureMenu'}[name])
        for _ in range(60):
            time.sleep(.025)
            try:
                with Image.open(path) as result:
                    frame = result.convert('RGBA')
                path.unlink()
                return frame
            except OSError:
                continue
        raise AssertionError(f'No valid capture: {name}')
    def verify_sprite(pixels, anime, flip=False):
        state = status()
        assert state['anime'] == anime and state['size'] == pixels, state
        captured = capture('pet.png').getchannel('A')
        n = state['frame']
        if pixels>288:
            with Image.open(app/'sprites'/'anime'/str(pixels)/f'{n}.png') as frame:
                expected = frame.getchannel('A')
        else:
            name = f'anime/{pixels//96}x' if anime else 'atlas'
            with Image.open(app/'sprites'/f'{name}.png') as atlas:
                col = json.loads((app/'sprites'/(name+'.json' if anime else 'frames.json')).read_text())['columns']
                size = pixels if anime else 96
                x,y = n%col*size,n//col*size
                expected = atlas.crop((x,y,x+size,y+size)).getchannel('A')
                expected = expected.resize((pixels,pixels),Image.Resampling.NEAREST)
        if flip:
            expected = expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        delta = ImageChops.difference(captured,expected)
        assert captured.size == expected.size and not delta.getbbox(), (
            state,captured.getbbox(),expected.getbbox(),delta.getextrema(),delta.getbbox())
    with (tmp/'log').open('w') as out:
        proc=sp.Popen(base,env=env,stdout=out,stderr=out)
        try:
            connection=events.accept()[0]
            time.sleep(.7)
            check('visible',True)
            check('platforms',1)
            check('level',2)
            if os.getenv('YUKINO_CHAT_TEST'):
                def info():
                    return json.loads(call('chatInfo'))
                call('click')
                call('openChat')
                time.sleep(.6)
                check('chat', True)
                assert info()['ready'], info()
                call('prompt')
                assert info()['editing']
                call('fill')
                call('save')
                assert not info()['editing']
                call('fill')
                call('submit')
                check('replying', True)
                for _ in range(360):
                    time.sleep(.5)
                    if info()['answer'] or not status()['replying']:
                        break
                assert info()['answer'] and not info()['phrase'], info()
                call('closeChat')
                check('chat', False)
                for _ in range(180):
                    time.sleep(1)
                    if not status()['replying']:
                        break
                time.sleep(.25)
                reply = info()
                print(reply)
                assert reply['phrase'] and reply['tokens'] and reply['speed'] > 0, reply
                assert reply['played'] > 1 and reply['sound'] == 2, reply
                call('click')
                call('openChat')
                time.sleep(.4)
                assert info()['count'] == 1 and not info()['phrase']
                if os.getenv('YUKINO_CHAT_PREVIEW'):
                    capture('chat.png').save(ROOT/'docs/chat.png')
                call('quit','pet')
                proc.wait(timeout=5)
                connection.close()
                proc=sp.Popen(base,env=env,stdout=out,stderr=out)
                connection=events.accept()[0]
                time.sleep(.7)
                call('click')
                call('openChat')
                time.sleep(.5)
                assert info()['count'] == 1 and 'characterPrompt=' in settings.read_text(), info()
                print('Chat, prompt, Gemma stream, voice, bubble and SQLite restart OK')
                call('quit','pet')
                proc.wait(timeout=4)
                return
            assert 'activity=2' in settings.read_text() and 'speech=false' in settings.read_text()
            call('glance')
            check('state','left')
            call('click')
            time.sleep(.2)
            check('menu',True)
            verify_sprite(192,False)
            before = capture('menu.png')
            call('anime')
            verify_sprite(192,True)
            after = capture('menu.png')
            # Both segments must visibly change selection.
            for x in (after.width-160,after.width-88):
                box = (x,58,x+72,84)
                delta = ImageChops.difference(before.crop(box), after.crop(box))
                assert delta.convert('RGB').getbbox()
            if os.environ.get('YUKINO_MENU_PREVIEW')=='1':
                after.save(ROOT/'docs/anime-menu.png')
            call('tiny')
            verify_sprite(96,True)
            call('size')
            verify_sprite(288,True)
            call('flip')
            verify_sprite(288,True,True)
            call('flip')
            call('large')
            verify_sprite(512,True)
            call('mediumLarge')
            verify_sprite(768,True)
            call('hold')
            check('state','drag')
            verify_sprite(768,True)
            call('falling')
            check('state','fall')
            verify_sprite(768,True)
            call('flip')
            verify_sprite(768,True,True)
            call('flip')
            call('breathe')
            call('pixels')
            verify_sprite(288,False)
            call('anime')
            verify_sprite(768,True)
            call('maxSize')
            verify_sprite(1024,True)
            call('flip')
            verify_sprite(1024,True,True)
            call('flip')
            call('pixels')
            verify_sprite(288,False)
            call('anime')
            verify_sprite(1024,True)
            call('small')
            verify_sprite(192,True)
            call('physics')
            check('gravity',False)
            call('physics')
            check('gravity',True)
            call('click')
            check('menu',False)
            assert call('blinkOnExhale')=='true'
            deadline=time.monotonic()+1.5
            while status()['state']!='blink':
                assert time.monotonic()<deadline, 'Missing blink on exhale'
                time.sleep(.025)
            time.sleep(.3)
            check('state','idle')
            print('Breath, blink and airborne cels OK')
            print('Mouse menu, settings, gaze OK')
            call('drag')
            time.sleep(1.0)
            check('edge',True)
            call('sit')
            time.sleep(.35)
            check('state','sit')
            call('click')
            frame=status()['frame']
            call('pixels')
            verify_sprite(192,False)
            call('anime')
            verify_sprite(192,True)
            check('frame',frame)
            call('click')
            x0,y0=json.loads(call('look'))[4:6]
            window['at'][0]-=68
            window['at'][1]-=45
            event('movewindow>>ab,1')
            x,y=json.loads(call('look'))[4:6]
            assert (x-x0,y-y0)==(-68,-45),(x0,y0,x,y)
            print('Drag, fall, contact and moving ledge OK')
            data['j/clients']=[]
            event('closewindow>>ab')
            time.sleep(.85)
            check('edge',False)
            check('state','idle')
            data['j/clients']=[window]
            event('openwindow>>ab,1,Test,T')
            call('leap')
            time.sleep(1.65)
            check('edge',True)
            call('run')
            time.sleep(.48)
            check('state','run')
            window['fullscreen']=2
            event('fullscreen>>1')
            check('visible',False)
            frame=status()['frame']
            time.sleep(.4)
            check('frame',frame)
            window['fullscreen']=0
            event('fullscreen>>0')
            check('visible',True)
            call('hide','pet')
            time.sleep(.15)
            check('visible',False)
            call('restore','pet')
            time.sleep(.3)
            check('visible',True)
            print('Close, leap, run, fullscreen, pause and restore OK')
            call('click')
            call('mediumLarge')
            verify_sprite(768,True)
            call('quit','pet')
            proc.wait(timeout=3)
            connection.close()
            proc=sp.Popen(base,env=env,stdout=out,stderr=out)
            connection=events.accept()[0]
            time.sleep(.55)
            check('level',2)
            call('click')
            verify_sprite(768,True)
            call('maxSize')
            verify_sprite(1024,True)
            call('click')
            call('sprint')
            time.sleep(.46)
            check('state','run')
            first=status()['frame']
            time.sleep(.19)
            check('state','run')
            assert status()['frame']!=first
            time.sleep(.95)
            check('state','idle')
            print('Full-size 1024 run and stop OK')
            call('quit','pet')
            proc.wait(timeout=3)
            print('Saved anime choice after restart OK')
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=4)
            log=(tmp/'log').read_text()
            print(log[-1500:])
            assert 'ERROR:' not in log and 'WARN qml' not in log and 'WARN scene' not in log
    saved = settings.read_text()
    assert 'activity=2' in saved and 'speech=false' in saved
    assert 'magnification=5' in saved and 'anime=true' in saved


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='yuki-test-') as temp:
        exercise(Path(temp))
