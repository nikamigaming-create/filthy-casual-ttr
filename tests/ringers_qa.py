"""Dead Ringers in the private profile: its plugin, models and add-on, after everything else in the load order."""
ESP='FCDeadRingers.esp'


def stage(root,profile,mod,files):
    if profile.name!='FC Private Playtest' or not all((d/'.fc-private-fixture').exists() for d in (profile,mod)):
        raise RuntimeError('Private fixture required')
    data=root/'build/dead-ringers/Data'
    made={mod/f.relative_to(data):f.read_bytes() for f in data.rglob('*') if f.is_file()}
    made[mod/'NVSE/Plugins/FCDeadRingers.dll']=(root/'build/dead-ringers/FCDeadRingers.dll').read_bytes()
    if any(p in files or p.exists() for p in made):
        raise RuntimeError('Occupied QA slot')
    for name in ('plugins.txt','loadorder.txt'):
        path=profile/name
        made[path]=files.get(path,path.read_bytes()).rstrip()+b'\r\n'+ESP.encode()+b'\r\n'
    print('Staging Dead Ringers',len(made)-2,'files',flush=True)
    return made
