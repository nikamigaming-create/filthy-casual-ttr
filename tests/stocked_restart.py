"""Save to a new private slot, quit normally and read it in a new process."""
import hashlib
import time
import uuid


def fingerprints(files):
    return tuple(hashlib.sha256(f.read_bytes()).digest() for f in files)


def run_twice(run, profile, marker, session):
    if (profile.name!='FC Private Playtest' or not (profile/marker).is_file() or
            'LocalSaves=true' not in (profile/'settings.ini').read_text() or session.exists()):
        raise RuntimeError('Expected the idle private QA profile with local saves')
    suffixes=('.fos','.nvse')
    source=[profile/'saves'/('FC_Stocked'+ext) for ext in suffixes]
    original=fingerprints(source)
    name='FC_RestartQA_'+uuid.uuid4().hex[:12]
    files=[profile/'saves'/(name+ext) for ext in suffixes]
    if any(f.exists() for f in files):
        raise RuntimeError('Occupied private save')
    probe=dict(name=name,files=files)
    try:
        run(probe)
        if not probe.get('reload') or fingerprints(files)!=probe['saved']:
            raise RuntimeError('Private save pair changed on first exit')
        run(probe)
        if not probe.get('verified') or fingerprints(files)!=probe['saved']:
            raise RuntimeError('Private save pair changed during reload')
        if probe.get('failed_exits'):
            raise RuntimeError(('Save test completed without clean exit',probe['failed_exits']))
    finally:
        if not session.exists():
            for f in files:
                f.unlink(missing_ok=True)
        if fingerprints(source)!=original:
            raise RuntimeError('Check changed FC_Stocked pair before continuing')


def check(probe, pid, xr, ttr, expr, core):
    # Do not use a load from the same process as proof of persistence.
    def snapshot():
        return (expr('player.GetItemCount 0000000F'),expr('player.GetParentCell'),
                expr('player.GetItemCount 00015169'))
    if not probe.get('reload'):
        initial=snapshot()
        ttr('player.AddItem 0000000F 7 1')
        time.sleep(.65)
        balance=snapshot()
        if balance!=(initial[0]+7,*initial[1:]) or not balance[1]:
            raise RuntimeError(('Missing inventory marker',initial,balance))
        ttr('save '+probe['name'])
        # Wait for both writers. Verify the exact same bytes after shutdown.
        prior=None
        for _ in range(22):
            time.sleep(.75)
            try:
                current=fingerprints(probe['files']) if all(f.stat().st_size for f in probe['files']) else None
            except (FileNotFoundError,PermissionError):
                current=None
            if current and prior==current:
                break
            prior=current
        else:
            raise RuntimeError('Save and NVSE co-save did not settle')
        probe.update(reload=True,pid=pid,balance=balance,saved=current)
        print('Stocked save written',pid,'caps',initial[0],balance[0],flush=True)
        return
    if pid==probe['pid'] or snapshot()!=probe['balance']:
        raise RuntimeError('Fresh process did not restore saved inventory and cell')
    xr('input clear','head pose 0 1.1 0 0 -9 0',
       'hand l grip pose -.35 .60 -.10 0 0 0','hand r grip pose .35 .60 -.10 0 0 0')
    time.sleep(.55)
    for button,delay in (('r on',.18),('l on',.09),('l off',.11),('l on',.15)):
        xr('thumbrest '+button)
        time.sleep(delay)
    xr('thumbrest l off','thumbrest r off')
    time.sleep(.55)
    info=core()
    if (info.get('pid')!=pid or info.get('openHand')!=0 or
            [p['slot'] for p in info['previews']]!=list(range(7))):
        raise RuntimeError('Missing stocked Aid page after restart')
    xr('btn b press 170')
    time.sleep(.55)
    closed=core()
    if closed['openHand']!=-1 or closed['menu'] or closed['previews'] or snapshot()!=probe['balance']:
        raise RuntimeError('Aid did not cancel cleanly after restart')
    probe['verified']=True
    print('Stocked save restored',probe['pid'],pid,'inventory, cell and Aid cancel verified',flush=True)
