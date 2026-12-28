"""Direct the picture in one live private session.

  python -B tests/picture_director.py open "<Documents/My Games/FalloutNV>" [extra flags]
  python -B tests/picture_director.py scene dawn
  python -B tests/picture_director.py read "player.GetPos X"
  python -B tests/picture_director.py close

`open` blocks for the length of the session. Run it in the background. A scene
is reloaded from picture_scenes.py each time, so a weak take can be rewritten
and shot again without starting the game.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
SESSION=ROOT/'work/private-playtest'
CLOSING=ROOT/'work/worlds/closed'
FLAGS=('--qa-only --archery --races --combined-slot --races-probe --sync-test --wrist-candidate --core-candidate '
       '--pool-candidate --candidate --loose-book --wheel-markers --reduced --raster --sound --no-dlss --widescreen')


def send(*cmds,timeout=150):
    ready,action=SESSION/'races-ready.json',SESSION/'races-probe.json'
    if not ready.exists() or action.exists():raise SystemExit('No idle session')
    step=time.time_ns()
    tmp=action.with_suffix('.pending')
    tmp.write_text(json.dumps(dict(step=step,cmds=cmds)))
    tmp.replace(action)
    limit=time.monotonic()+timeout
    while time.monotonic()<limit:
        time.sleep(.1)
        try:reply=json.loads(ready.read_text())
        except (OSError,ValueError):
            if not SESSION.exists():raise SystemExit('The private game ended before replying')
            continue
        if reply['step']==step:return reply['results']
    raise SystemExit('The session did not answer')


def main():
    verb,*args=sys.argv[1:]
    if verb=='open':
        CLOSING.unlink(missing_ok=True)
        env=dict(os.environ,FC_TTR_VERSION='1.3',FC_TTR_REVISION='1.3.1',FC_QA_PRIVATE_VFS='1',FC_ARCHERY_KIT='0',FC_WASTE_CASE='smoke')
        raise SystemExit(subprocess.run([sys.executable,'-B','-u',str(ROOT/'tests/private-playtest.py'),args[0],*FLAGS.split(),*args[1:]],cwd=ROOT,env=env).returncode)
    if verb=='scene':out=send(['case','picture',*args],timeout=float(os.getenv('FC_SCENE_SECONDS','150')))
    elif verb=='read':out=send(['expr',*args])
    elif verb=='xr':out=send(['xr',*args])
    elif verb=='do':out=send(['console',*args])
    elif verb=='core':out=send(['core'])
    elif verb=='close':
        CLOSING.touch()     # Ends the scene in progress and the list after it: work/worlds/film.sh.
        out=send(['end'])
    else:raise SystemExit(__doc__)
    print(json.dumps(out,indent=1)[:6000])
    if verb=='scene' and out:raise SystemExit(1)


if __name__=='__main__':main()
