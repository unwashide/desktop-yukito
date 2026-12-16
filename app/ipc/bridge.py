"""Read-only Hyprland sockets. No shell commands or window titles leave this process."""
import json
import os
import select
import socket
import sys
from time import monotonic


def emit(**data):
    print(json.dumps(data, separators=(',', ':')), flush=True)


def request(folder, key):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        sock.connect(folder + '/.socket.sock')
        sock.sendall(('j/' + key).encode())
        data = bytearray()
        while part := sock.recv(65536):
            data.extend(part)
        return json.loads(data.decode(errors='replace'))


def summarize(monitors, clients):
    result = []
    for m in monitors:
        if m.get('disabled'):
            continue
        active = m['activeWorkspace']['id']
        special = m.get('specialWorkspace', {}).get('id', 0)
        wins = []
        blocked = False
        for c in clients:
            if not c.get('mapped') or c.get('hidden') or c.get('monitor') != m['id']:
                continue
            ws = c['workspace']['id']
            if not (ws == active or (special and ws == special) or c.get('pinned')):
                continue
            # Maximized is 1, fullscreen is 2 (also covers fullscreen+maximized).
            blocked |= bool((int(c.get('fullscreen',0)) | int(c.get('fullscreenClient',0))) & 2)
            x, y = c['at']
            w, h = c['size']
            wins.append(dict(key=c['address'], x=x-m['x'], y=y-m['y'], w=w, h=h,
                             floating=bool(c.get('floating')), special=bool(special and ws==special),
                             rank=c.get('focusHistoryID',0)))
        result.append(dict(name=m['name'], x=m['x'], y=m['y'], focused=m.get('focused',False),
                           reserved=m.get('reserved',[0]*4), blocked=blocked, windows=wins))
    return result


def serve(folder):
    # Socket2 notifications are coalesced. A late query sees settled tiling geometry.
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as events:
        events.connect(folder+'/.socket2.sock')
        pending, settle = monotonic(), None
        cache = None
        partial = cmd = b''
        while True:
            times = [t for t in (pending,settle) if t is not None]
            wait = max(0, min(times)-monotonic()) if times else None
            ready, _, _ = select.select([events,0], [], [], wait)
            if 0 in ready:
                chunk = os.read(0,4096)
                if not chunk:
                    return
                *lines, cmd = (cmd+chunk).split(b'\n')
                if b'refresh' in lines:
                    pending=monotonic()
                if b'cursor' in lines:
                    pos=request(folder,'cursorpos')
                    emit(cursor=[pos['x'],pos['y']])
            if events in ready:
                chunk=events.recv(65536)
                if not chunk:
                    raise ConnectionError('Hyprland event socket closed')
                *lines, partial = (partial+chunk).split(b'\n')
                for line in lines:
                    event, _, payload = line.partition(b'>>')
                    if event == b'fullscreen' and payload==b'1':
                        emit(block=True)
                        cache=None
                    if event.startswith((b'openwindow', b'closewindow', b'movewindow',b'activewindow',
                                         b'fullscreen',b'workspace', b'focusedmon', b'moveworkspace',
                                         b'changefloatingmode',b'activelayout',b'activespecial',b'pin',
                                         b'monitor',b'configreloaded',b'minimize',b'resizewindow',
                                         b'openlayer',b'closelayer',b'togglegroup')):
                        if event in (b'openlayer',b'closelayer') and payload==b'yukino-pet':
                            continue
                        if pending is None:
                            pending=monotonic()+.045
                        settle=monotonic()+.46
            now=monotonic()
            if (pending is not None and now>=pending) or (settle is not None and now>=settle):
                pending=None
                if settle is not None and now>=settle:
                    settle=None
                snap=summarize(request(folder,'monitors'),request(folder,'clients'))
                if snap!=cache:
                    emit(screens=snap)
                    cache=snap


if __name__=='__main__':
    try:
        serve(os.environ['XDG_RUNTIME_DIR']+'/hypr/'+os.environ['HYPRLAND_INSTANCE_SIGNATURE'])
    except (OSError,ValueError,KeyError) as e:
        print('Yukino IPC:',e,file=sys.stderr)
        sys.exit(1)
