"""Build and smoke-test the current platform."""
from pathlib import Path
import os
import platform
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
mac = sys.platform=='darwin'
arch = platform.machine()
suffix = ('macOS-AppleSilicon' if arch=='arm64' else 'macOS-Intel') if mac else 'Windows'
if sys.platform not in ('darwin','win32') or (sys.argv[1:] and sys.argv[1]!=suffix):
    raise SystemExit('Run on the matching platform and architecture')
out = root/'dist'/suffix
upload = root/'dist/upload'
upload.mkdir(exist_ok=True,parents=True)
os.environ.setdefault('PYINSTALLER_CONFIG_DIR',str(root/'build/cache'/suffix))
args = ['--collect-all','keyring','--noconfirm','--windowed','--name','PocketDeck','--paths',str(root),
        '--distpath',str(out),'--workpath',str(root/'build'/suffix),
        '--add-data',str(root/'pocketdeck/web')+os.pathsep+'pocketdeck/web']
if mac:
    args += ['--hidden-import','pystray._darwin','--icon','packaging/icon.icns','--osx-bundle-identifier','pl.smileyy.pocketdeck','--target-arch',arch]
else:
    from importlib.util import find_spec
    # Bundle only the client library. Importing the driver wrapper requires a live bus.
    client = Path(find_spec('vgamepad').origin).parent/'win/vigem/client/x64/ViGEmClient.dll'
    args += ['--add-binary',str(client)+os.pathsep+'vgamepad/win/vigem/client/x64',
             '--hidden-import','pystray._win32','--icon','packaging/icon.png','--onefile']
from PyInstaller.__main__ import run
run(args+['packaging/entry.py'])
if mac:
    app = out/'PocketDeck.app'
    exe = app/'Contents/MacOS/PocketDeck'
    subprocess.run(['lipo',exe,'-verify_arch',arch],check=True)
    subprocess.run([exe,'--self-test'],check=True,timeout=30)
    subprocess.run(['ditto','-c','-k','--keepParent',app,upload/f'PocketDeck-{suffix}.zip'],check=True)
else:
    exe = out/'PocketDeck.exe'
    subprocess.run([exe,'--self-test'],check=True,timeout=45)
    shutil.copy2(exe,upload/'PocketDeck-Windows.exe')
