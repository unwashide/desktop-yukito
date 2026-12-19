"""Verify the APK's assets and permissions with Python 3 and build-tools."""
from pathlib import Path
import json, os, struct, subprocess, sys, zipfile

root = Path(__file__).resolve().parents[1]
apk = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'build/local/Yukino.apk'
sdk = os.getenv('ANDROID_HOME', os.getenv('ANDROID_SDK_ROOT', str(Path.home() / 'Android/Sdk')))
bt = Path(os.getenv('BUILD_TOOLS', str(Path(sdk) / 'build-tools/35.0.0')))
subprocess.run([bt/'apksigner', 'verify', '--verbose', apk], check=True)
subprocess.run([bt/'zipalign', '-c', '4', apk], check=True)
perms = subprocess.check_output([bt/'aapt','dump','permissions',apk], text=True)
expected = {'FOREGROUND_SERVICE', 'FOREGROUND_SERVICE_SPECIAL_USE', 'POST_NOTIFICATIONS', 'SYSTEM_ALERT_WINDOW'}
assert set(l.split("'")[1].split('.')[-1] for l in perms.splitlines() if 'uses-permission:' in l) == expected
with zipfile.ZipFile(apk) as z:
    assert z.testzip() is None
    assets = {n for n in z.namelist() if n.startswith('assets/')}
    assert assets == {'assets/atlas.png','assets/frames.json'}
    for f in assets:
        assert z.read(f) == (root/'app/src/main'/f).read_bytes()
    w,h = struct.unpack('>II', z.read('assets/atlas.png')[16:24])
    data = json.loads(z.read('assets/frames.json'))
    assert w == data['size']*data['columns']
    count = len(data['frames'])
    assert h == data['size']*((count+data['columns']-1)//data['columns'])
    used=set()
    for clip in data['states'].values():
        assert 0 < clip['anchor'] <= data['size']
        for n,t in clip['frames']:
            assert 0 <= n < count and t>0
            used.add(n)
    assert len(used)==count
    assert b'Ldev/unwashide/yukino/PetService;' in z.read('classes.dex')
    print(f"OK: {len(data['states'])} states, {count} tiles, exact assets. Permissions OK.")
