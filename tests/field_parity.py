"""Check the same live FILTHY menu on the full Pip-Boy and the raised wrist."""
import time


def close_full(xr, core, ttr):
    """Let the native device close before withdrawing the wrist."""
    before=core()['menu']
    if before:
        xr('trigger l .99')
        time.sleep(.15)
        xr('trigger l 0')
        time.sleep(1.3)
    after=core()['menu']
    if after:
        ttr('TogglePipBoy 1002')
        time.sleep(1.5)
    final=core()['menu']
    print('Pip-Boy exit',before,after,final,flush=True)
    if final:raise RuntimeError('Full Pip-Boy did not return to gameplay')


def check(xr, ttr, state, take, pid, core):
    tabs=('QUICK','FLASHLIGHT','COMFORT','GEAR','CONTROLS','WORLD')
    previous={}
    def device(button):
        ttr('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::'+str(button)+')')
        time.sleep(.32)

    def page(wrist, tab, selected):
        for _ in range(20):
            p=state('wrist-settings-state.json')
            if (p.get('pid')==pid and p.get('title')=='FILTHY / '+tab and
                    p.get('selected')==selected and 'onArm' in p and bool(p['onArm'])==wrist):
                if (len(p['labels'])==len(p['values'])==p['count'] and
                        all(row.strip() for row in p['labels'])):
                    return p
            time.sleep(.08)
        raise RuntimeError(('Field page missing',wrist,tab,selected,str(p)[:220]))

    for wrist in (False,True):
        if wrist:close_full(xr,core,ttr)
        xr('input clear','head pose 0 1.11 0 0 -10 0',
           'hand l grip pose -.23 .75 -.27 0 24 -8','hand r grip pose .2 .78 -.3 0 18 9')
        time.sleep(.9)
        if wrist:
            xr('head to 0 1.11 0 8 -26 0 1100','hand l to grip -.07 .97 -.45 -12 47 152 1150',
               'hand r to grip -.045 .96 -.28 0 -15 0 1100')
            time.sleep(1.5)
        else:
            ttr('TogglePipBoy 1002')
            time.sleep(1.1)
        xr('trigger r .99')
        time.sleep(.35)
        for _ in range(7):
            xr('grip r 1')
            time.sleep(.19)
            xr('grip r 0')
            time.sleep(.48)
            p=state('wrist-settings-state.json')
            if p.get('title')=='FILTHY / QUICK' and bool(p.get('onArm'))==wrist:break
        xr('trigger r 0')
        page(wrist,'QUICK',0)
        if wrist:
            # Bring the display to reading distance with the same native
            # tracked-arm turn used by the wrist tutorial.
            xr('head to 0 1.11 0 -3 -27 0 950','hand l to grip .115 1.045 -.267 -137.95 19.6 -167.1 1050',
               'hand r to grip .32 .72 -.24 5 36 9 950')
            time.sleep(1.35)
        for i,tab in enumerate(tabs):
            device(7150+i)
            p=page(wrist,tab,0)
            rows=list(zip(p['labels'],p['values']))
            print('Field screen',wrist,tab,len(rows),flush=True)
            if wrist:
                if rows!=previous[tab]:
                    raise RuntimeError(('Field content differs',tab,previous[tab],rows))
            else:
                previous[tab]=rows
            if tab=='GEAR':
                # Continue a natural head turn through the paired frames.
                xr('head to .02 1.12 -.012 1 -28 0 3500' if wrist else
                   'head to -.025 1.12 -.012 4 -11 0 3500')
                take('parity-wrist' if wrist else 'parity-full')
                page(wrist,tab,0)
            pages=list(range(0,len(rows),7))
            for selected in pages[1:]:
                device(7118)
                page(wrist,tab,selected)
            for selected in reversed(pages[:-1]):
                device(7117)
                page(wrist,tab,selected)
            if tab=='CONTROLS' and not wrist:
                if rows[0][0]!='Controller bindings':
                    raise RuntimeError(('Controller editor moved',rows))
                device(7120)
                editor=state('wrist-settings-state.json')
                if not editor.get('title','').startswith('CONTROLS / SLOT ') or not editor.get('controllerPicture'):
                    raise RuntimeError(('Controller panel missing',str(editor)[:320]))
                take('parity-controller')
                device(7116)
                page(wrist,tab,0)
        device(7150)
        page(wrist,'QUICK',0)
    xr('input clear','hand l to grip -.23 .75 -.27 0 24 -8 800','hand r to grip .2 .78 -.3 0 18 9 800')
    time.sleep(1.1)
    if core().get('menu')!=0:raise RuntimeError('Wrist did not return to gameplay')
    print('Field parity',len(previous),'tabs',sum(map(len,previous.values())),'rows',flush=True)
