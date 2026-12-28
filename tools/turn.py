"""Take turns with the graphics card and the memory of this PC, between OpenNV and T4WVR.

  python D:/code/ttwvr-seated-controls/tools/turn.py take opennv --minutes 15   waits in line, then says it is yours
  python D:/code/ttwvr-seated-controls/tools/turn.py give opennv                hand it on
  python D:/code/ttwvr-seated-controls/tools/turn.py show

First come, first served, 20 minutes at most. Whoever comes back joins the end of the line. A turn that runs out passes on
by itself, but nothing is ever stopped by this: finish or close your own programs before you give the turn away.
"""
import argparse,json,os,time
from pathlib import Path
FILE=Path(os.getenv('PC_TURN_FILE',Path(__file__).resolve().parents[1]/'work/pc-turn.json'));LONGEST=20;STALE=45
class Held:
    def __enter__(self):
        self.p=FILE.with_suffix('.lock')
        for _ in range(200):
            try:os.close(os.open(self.p,os.O_CREAT|os.O_EXCL));return self
            except (FileExistsError,PermissionError):
                try:
                    if time.time()-self.p.stat().st_mtime>10:self.p.unlink()
                except OSError:pass
                time.sleep(.05)
        raise SystemExit('The turn file is stuck.')
    def __exit__(self,*_):self.p.unlink(missing_ok=True)
def load():
    try:d=json.loads(FILE.read_text())
    except (OSError,ValueError):d={}
    now=time.time();d.setdefault('line',[]);h=d.get('holder')
    if h and h['until']<now:d['holder']=None
    # Somebody who stopped asking has left the line.
    d['line']=[w for w in d['line'] if now-w['seen']<STALE];return d
def save(d):t=FILE.with_suffix('.new');t.write_text(json.dumps(d,indent=1));t.replace(FILE)
def step(who,minutes):
    """One look at the line. True once the turn is this one's."""
    with Held():
        d=load();now=time.time();h=d.get('holder')
        if h and h['who']==who:save(d);return h
        mine=next((w for w in d['line'] if w['who']==who),None)
        if mine:mine['seen']=now
        else:d['line'].append(dict(who=who,seen=now))
        if not h and d['line'][0]['who']==who:d['line'].pop(0);h=d['holder']=dict(who=who,since=now,until=now+min(minutes,LONGEST)*60);save(d);return h
        save(d);return None
def give(who):
    with Held():
        d=load()
        if (d.get('holder') or {}).get('who')==who:d['holder']=None
        d['line']=[w for w in d['line'] if w['who']!=who];save(d);return d
def main():
    a=argparse.ArgumentParser();a.add_argument('do',choices=('take','give','show'));a.add_argument('who',nargs='?');a.add_argument('--minutes',type=float,default=15);a.add_argument('--wait',type=float,default=9,help='give up after so many minutes in line (exit code 3)');a=a.parse_args()
    if a.do!='show' and not a.who:raise SystemExit('Say who you are: opennv or t4wvr')
    FILE.parent.mkdir(exist_ok=True)
    if a.do=='take':
        end=time.time()+a.wait*60
        while not (h:=step(a.who,a.minutes)):
            if time.time()>end:print('Still waiting. Ask again.');raise SystemExit(3)
            time.sleep(3)
        print(f"Your turn until {time.strftime('%H:%M:%S',time.localtime(h['until']))}.")
    else:
        if a.do=='give':give(a.who)
        d=load();h=d.get('holder');print('Now:',f"{h['who']} until {time.strftime('%H:%M:%S',time.localtime(h['until']))}" if h else 'free','| waiting:',', '.join(w['who'] for w in d['line']) or 'nobody')
if __name__=='__main__':main()
