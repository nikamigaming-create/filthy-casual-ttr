"""The one current Windows build.

  python -B tools/current.py build      every plugin from this source, then every offline check
  python -B tools/current.py candidate  build, audit and package for MO2 without installing
  python -B tools/current.py check      recheck the existing ZIP against current build inputs
  python -B tools/current.py install    rebuild, package, then deploy to FC Core Plus 1.3
  python -B tools/current.py            same as candidate. The active profile is left alone

Use candidate for private validation. Install is a separate deployment action.
"""
import concurrent.futures as pool, os, subprocess, sys, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ENV=dict(os.environ,FC_TTR_VERSION='1.3',FC_TTR_REVISION='1.3.1')
# Render the guide from the same source as the lessons, including text-only edits.
# Each recipe writes only to its own folder, so they can run side by side.
BUILDS={'core, input, comfort, support':['build.cmd'],'archery':['build.cmd','archery','dlls'],'easy pete':['build.cmd','easy-pete'],
        'pool':['pool-vr\\build.cmd'],'vehicles':['vehicle-vr\\build.cmd'],'enclave':['enclave-vr\\build.cmd'],
        'native settings, eyebot':['eyebot\\build.cmd'],'settlements':['settlement-vr\\build.cmd'],'simulator':['xrsim\\build.cmd']}
CHECKS={n:[sys.executable,'-B','tests/'+n+'.py'] for n in ('check-standalone','check-ttr13-abi','check-combined-slots','check-playable-races',
        'check-headset-checklist','headset-candidate-check','pool_table')}


CHECKS['pool physics']=[sys.executable,'-B','tests/pool_physics/run.py']


def run(name,cmd):
    t=time.time()
    r=subprocess.run(cmd,cwd=ROOT,env=ENV,stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace')
    return name,r.returncode,r.stdout+r.stderr,time.time()-t


def together(jobs):
    bad=[]
    with pool.ThreadPoolExecutor(min(2,len(jobs))) as ex:
        for f in pool.as_completed([ex.submit(run,n,c) for n,c in jobs.items()]):
            name,code,text,took=f.result()
            print(f"{'ok  ' if not code else 'FAIL'} {name} {took:.0f}s",flush=True)
            if code:
                bad.append(name)
                print('\n'.join(text.splitlines()[-25:]),flush=True)
    if bad:
        raise SystemExit('Stopped. Nothing installed. Failed: '+', '.join(bad))


def build():
    from fc_build_inputs import sources,record
    from terminal_installer import DLLS
    # Generate the one header that the archery recipe updates before
    # fingerprinting. It must remain unchanged across the parallel build.
    subprocess.run([sys.executable,'-B','-m','archery.spec'],check=True,cwd=ROOT,env=ENV)
    before=sources()
    subprocess.run([sys.executable,'-B','tools/build_tutorial_assets.py'],cwd=ROOT,check=True,env=ENV)
    together({n:['cmd','/d','/c','.\\'+c[0],*c[1:]] for n,c in BUILDS.items()})
    together(CHECKS)
    record(before,DLLS.values())


def install():
    # Preflight has already built and checked the package. Verify the
    # developer slot and compare it with the same archive after deployment.
    for group in ((['tools/play_everything.py','--update-races'],),(['tools/headset_candidate.py','--check'],['tools/play_everything.py','--check'],['tools/terminal_installer.py','--verify'])):
        with pool.ThreadPoolExecutor(3) as ex:
            done=list(ex.map(lambda c:run(c[0],[sys.executable,'-B',*c]),group))
        for cmd,(name,code,text,took) in zip(group,done):
            print('\n'.join(text.splitlines()[-8:]),flush=True)
        bad=[' '.join(c) for c,d in zip(group,done) if d[1]]
        if bad:
            raise SystemExit('Stopped at '+', '.join(bad))


if __name__=='__main__':
    os.environ.update(FC_TTR_VERSION=ENV['FC_TTR_VERSION'],FC_TTR_REVISION=ENV['FC_TTR_REVISION'])
    what=sys.argv[1:] or ['candidate']
    if what==['check']:
        together(CHECKS)
        subprocess.run([sys.executable,'-B','tools/terminal_installer.py','--verify'],check=True,cwd=ROOT,env=ENV)
        raise SystemExit(0)
    if what not in (['build'],['candidate'],['install'],['build','install']):
        raise SystemExit(__doc__)
    build()
    if what!=['build']:
        subprocess.run([sys.executable,'-B','tools/terminal_installer.py'],check=True,cwd=ROOT,env=ENV)
    if 'install' in what:
        install()
