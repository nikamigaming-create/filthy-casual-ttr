'''Generate the table add-on from the selected, verified installer UDFs.
Unrecognized script revisions fail closed. Never edit installed scripts.'''
from .catalog import HERE,ESP,STAKES,LEVELS,CAPS,check,rows
from .assets import BALLS
from .clearance import START as APRON_START

UDF='NVSE/user_defined_functions/FilthyCasualPool/'
ACTIVATE='NVSE/user_defined_functions/Minigames/Pool/Activate.txt'
TABLE='StringToRef "00107D7B"'
TEMP='*_FC_Tour'
def form(src,n):
    return f'GetFormFromMod "{src}" "{n:06X}"'

def script(name):
    return f'(CompileScript "FilthyCasualPool/{name}.txt")'

def change(s,old,new):
    check(s.count(old)==1,('Unknown current script',repr(old[:65]),s.count(old)))
    return s.replace(old,new)

def between(s,head,tail,repl):
    i=s.index(head)
    j=s.index(tail,i+1)
    return change(s,s[i:j],repl)

def clean(name):
    return name.replace('"','')

def message(fn,prompt,options):
    check(len(options)<=8 and all(len(s)<=43 and '|' not in s for s in options),options)
    return f'MessageBoxExAlt {script(fn)} "'+'|'.join([prompt]+options)+'"'

def shifts(rooms,people):
    # Current package numbers differ from PKDT bytes. Only explicitly
    # checked, normal duties can be interrupted at a challenger's home.
    # A scene, travel to a quest, follower order, scripted backup, dialogue,
    # combat, sleep or unrecognized package must leave the visit untouched.
    known=list(rows('availability.psv'))
    prefix='int rival\nref duty\nint action\nbegin function {rival, duty, action}\n    SetFunctionValue 0\n'
    main=prefix
    for start in range(3,len(people),8):
        sub=prefix
        section=people[start:start+8]
        fn=f'TourDuty{start//8+1:02d}'
        main+=f'''    if eval rival <= {section[-1].number}
        SetFunctionValue (Call {script(fn)} rival duty action)
        return
    endif
'''
        for a in section:
            allowed=[r for r in known if int(r['number'])==a.number]
            check(allowed,'Missing availability '+a.name)
            for row in allowed:
                sub+=f'''    if eval rival == {a.number} && action == {int(row['action'])} && duty && duty == ({form(row['owner'],int(row['package'],16))})
        SetFunctionValue 1
        return
    endif
'''
        yield fn,sub+'end'
    yield 'TourDuty',main+'end'

def ledgers(rooms,people):
    # JIP's key argument is literal even when passed an NVSE string_var.
    # Emit an explicit key for each opponent (each difficulty for Sunny).
    prefix='int rival\nint tier\nint status\nbegin function {rival, tier, status}\n    SetFunctionValue -1\n'
    main=prefix
    for i in range(0,len(people),12):
        section=people[i:i+12]
        part=prefix
        fn=f'TourRecord{i//12+1:02d}'
        main+=f'''    if eval rival <= {section[-1].number}
        SetFunctionValue (Call {script(fn)} rival tier status)
        return
    endif
'''
        for r in section:
            for p in r.prizes:
                key=p['key']
                part+=f'''    if eval rival == {r.number} && tier == {LEVELS.index(p['skill'])}
        if eval (status == 1 || status == 2) && (PlayerRef.AuxVarGetFlt "{key}") == status - 1
            PlayerRef.AuxVarSetFlt "{key}" status
        endif
        SetFunctionValue (PlayerRef.AuxVarGetFlt "{key}")
        return
    endif
'''
        yield fn,part+'end'
    yield 'TourRecord',main+'end'

def cards(rooms,people):
    yield 'TourCount',f'begin function {{}}\n    SetFunctionValue {len(people)}\nend'
    prefix='array_var card\nint rival\nint tier\nbegin function {card, rival, tier}\n    SetFunctionValue 0\n'
    main=prefix
    for i in range(0,len(people),7):
        sub=prefix
        section=people[i:i+7]
        fn=f'TourCard{i//7+1:02d}'
        main+=f'''    if eval rival <= {section[-1].number}
        SetFunctionValue (Call {script(fn)} card rival tier)
        return
    endif
'''
        for r in section:
            room=rooms[r.stop]
            for p in r.prizes:
                level=LEVELS.index(p['skill'])
                cond=f' && tier == {level}' if r.number==1 else ''
                sub+=f'''    if eval rival == {r.number}{cond}
        let card["actor"] := {form(r.owner,r.reference)}
        let card["name"] := "{clean(r.name)}"
        let card["stop"] := {room.number}
        let card["active"] := {int(room.enabled)}
        let card["cue"] := {form(p['plugin'],p['form'])}
        let card["tier"] := {level}
        let card["caps"] := {p['caps']}
        let card["title"] := "{p['cue']}"
        SetFunctionValue 1
        return
    endif
'''
        yield fn,sub+'end'
    yield 'TourCard',main+'end'
    stop='''ref target
begin function {target}
    SetFunctionValue 0
    if eval target == 0 || target.GetDisabled || (target.GetParentCell) != (player.GetParentCell)
        return
    endif
'''
    for room in rooms.values():
        if not room.enabled:continue
        for number in room.tables:
            stop+=f'''    if eval target == ({form(room.source(),number)})
        SetFunctionValue {room.number}
        return
    endif
'''
    yield 'TourStop',stop+'end'
    # A stop can have five tables. Use a stable per-reference key and
    # keep Prospector compatible with the base-only table.
    identity='ref target\nbegin function {target}\n    SetFunctionValue 0\n'
    for room in rooms.values():
        if not room.enabled:continue
        check(len(room.tables)<32,room.title)
        for index,number in enumerate(room.tables,1):
            key=(room.number-1)*32+index
            identity+=f'''    if eval target == ({form(room.source(),number)})
        SetFunctionValue {key}
        return
    endif
'''
    yield 'TableId',identity+'end'
    # Split cue recognition into small units to stay below the game's compiler limit.
    cue='ref weapon\nbegin function {weapon}\n    SetFunctionValue 0\n'
    for i in range(1,len(people),18):
        fn='TourWeapon'+str(i)
        part='ref weapon\nbegin function {weapon}\n    SetFunctionValue 0\n'
        for r in people[i:i+18]:
            part+=f'''    if eval weapon == ({form(ESP,r.reward()['form'])})
        SetFunctionValue 1
        return
    endif
'''
        cue+=f'''    if eval (Call {script(fn)} weapon) == 1
        SetFunctionValue 1
        return
    endif
'''
        yield fn,part+'end'
    yield 'TourWeapon',cue+'end'

def menus(rooms,people):
    book='''int location
begin function {location}
'''
    for dest in rooms.values():
        if not dest.enabled:continue
        opponents=[a for a in people if a.stop==dest.stop]
        if not opponents:continue
        fn=f'TourList{dest.number}'
        head=dest.title.upper()
        book+=f'''    if eval location == {dest.number}
        Call {script(fn+'a')}
        return
    endif
'''
        for start in range(0,len(opponents),5):
            page=fn+chr(97+start//5)
            entries=opponents[start:start+5]
            options=[clean(r.name) for r in entries]
            pick='int button\nbegin function {button}\n'
            for i,r in enumerate(entries):
                pick+=f'''    if eval button == {i}
        PlayerRef.AuxVarSetFlt "{TEMP}Challenger" {r.number}
        Call {script('TourPrize')} {r.number}
        return
    endif
'''
            for offset,label in ((5,'Next'),(-5,'Previous')):
                if 0<=start+offset<len(opponents):
                    dst=fn+chr(97+(start+offset)//5)
                    pick+=f'''    if eval button == {len(options)}
        Call {script(dst)}
        return
    endif
'''
                    options.append(label)
            pick+=f'''    if eval button == {len(options)}
        Call {script('TourOpen')}
    endif
end'''
            options.append('Back')
            yield page,'begin function {}\n    '+message(page+'Pick',head,options)+'\nend'
            yield page+'Pick',pick
    yield 'TourList',book+'    MessageEx "Open table. No local challenge here."\nend'
    prize='''int rival
begin function {rival}
'''
    names={1:"Sunny Smiles",2:"Easy Pete",3:"Chet"}
    for part in range(0,len(people),14):
        sub='int rival\nbegin function {rival}\n'
        subname='TourDetails'+str(part//14+1)
        group=people[part:part+14]
        for r in group:
            if not rooms[r.stop].enabled:continue
            if r.number==1:
                terms="SUNNY SMILES  /  SET SKILL IN POOL OPTIONS%rRookie   50 caps   /   Regular   150   /   Shark   350%rPlus Sunny's matching cue"
            else:
                p=r.reward()
                terms=f'{clean(r.name).upper()}  /  {p["skill"].upper()}%r{p["cue"]}   +   {p["caps"]} caps'
            btns=['Nine-ball','Back'] if r.number in (2,3) else ['Nine-ball','Eight-ball','Six-red snooker','Back']
            sub+=f'''    if eval rival == {r.number}
        {message('TourAccept',terms+'%rFirst win only',btns)}
        return
    endif
'''
        yield subname,sub+'end'
        prize+=f'''    if eval rival <= {group[-1].number}
        Call {script(subname)} rival
        return
    endif
'''
    yield 'TourPrize',prize+'end'

def actions(rooms,people):
    apron='ref target\nbegin function {target}\n    SetFunctionValue 0\n'
    for room in rooms.values():
        if room.enabled and room.origin=='New':
            apron+=f'''    if eval target == ({form(ESP,room.tables[0])})
        SetFunctionValue ({form(ESP,APRON_START+room.number)})
        return
    endif
'''
    yield 'TourApron',apron+'end'
    yield 'Activate',f'''ref target
ref who
int location
begin function {{target,who}}
    if eval who != player || (PlayerRef.AuxVarGetFlt "*_FC_PoolActive")
        return
    endif
    let location := Call {script('TourStop')} target
    if eval location == 0
        MessageEx "Table unavailable."
        return
    endif
    PlayerRef.AuxVarSetRef "{TEMP}Table" target
    PlayerRef.AuxVarSetFlt "{TEMP}Challenger" 0
    Call {script('TourOpen')}
end'''
    names='ref tableRef\nint location\nbegin function {}\n'
    names+=f'''    let tableRef := PlayerRef.AuxVarGetRef "{TEMP}Table"
    let location := Call {script('TourStop')} tableRef
'''
    for dest in rooms.values():
        if not dest.enabled:continue
        roster=any(a.stop==dest.stop for a in people)
        opts=['Practice','Trick shots','Two players']
        if roster:opts+=['Opponents and prizes']
        if dest.stop=='gs':opts+=['Watch Pete vs Sunny']
        opts+=['Cancel']
        fn='TourMain' if roster else 'TourEmpty'
        if dest.stop=='gs':fn='TourHome'
        names+=f'''    if eval location == {dest.number}
        {message(fn,dest.title.upper(),opts)}
        return
    endif
'''
    yield 'TourOpen',names+'end'
    for fn in ('TourMain','TourEmpty','TourHome'):
        fntext=f'''int button
ref tableRef
int location
begin function {{button}}
    if eval PlayerRef.AuxVarGetFlt "*_FC_PoolActive"
        return
    endif
    let tableRef := PlayerRef.AuxVarGetRef "{TEMP}Table"
    let location := Call {script('TourStop')} tableRef
    if eval location == 0
        return
    endif
    if eval button >= 0 && button <= 2
        PlayerRef.AuxVarSetFlt "{TEMP}Next" 0
        Call {script('ChooseMode')} button
'''
        if fn!='TourEmpty':
            fntext+=f'''    elseif eval button == 3
        Call {script('TourList')} location
'''
        if fn=='TourHome':
            fntext+='''    elseif eval button == 4 && location == 1
        PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 15
'''
        yield fn,fntext+'    endif\nend'
    yield 'TourAccept',f'''int button
int rival
int location
int ask
ref tableRef
begin function {{button}}
    if eval PlayerRef.AuxVarGetFlt "*_FC_PoolActive"
        return
    endif
    let tableRef := PlayerRef.AuxVarGetRef "{TEMP}Table"
    let location := Call {script('TourStop')} tableRef
    let rival := PlayerRef.AuxVarGetFlt "{TEMP}Challenger"
    PlayerRef.AuxVarErase "{TEMP}Challenger"
    if eval location == 0 || rival < 1 || button < 0
        return
    endif
    if eval rival == 2 || rival == 3
        if eval button == 0 && location == 1
            let ask := 11 + rival
        endif
    elseif eval button == 0
        let ask := 6
    elseif eval button == 1
        let ask := 2
    elseif eval button == 2
        let ask := 10
    endif
    if eval ask == 0
        Call {script('TourList')} location
        return
    endif
    PlayerRef.AuxVarSetFlt "{TEMP}Next" rival
    PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" ask
end'''

def prepare_start(s):
    s=change(s,'int FCSunnyPrize','''int FCSunnyPrize
int iVisitor
int iRival
int iStop
array_var card
ref rRival''')
    s=change(s,'    let rTable := StringToRef "00107D7B"',f'''    let rTable := PlayerRef.AuxVarGetRef "{TEMP}Table"
    let iRival := PlayerRef.AuxVarGetFlt "{TEMP}Next"
    PlayerRef.AuxVarErase "{TEMP}Next"
    let iStop := Call {script('TourStop')} rTable
    if eval iStop == 0
        let rTable := {TABLE}
        let iStop := Call {script('TourStop')} rTable
    endif
    if eval iStop == 0 || (player.GetDistance rTable) > 700
        MessageEx "Step up to your table first."
        SetFunctionValue -6
        return
    endif
    if eval iStop != 1
        let iVisitor := 1
    endif''')
    s=change(s,'    if eval currentCue\n',f'''    if eval currentCue
        let FCSunnyPrize := Call {script('TourWeapon')} currentCue
''')
    s=between(s,'    if eval opponent == 1 && (SunnyRef.GetDead','        MessageEx "Pool equipment is still settling.',f'''    if eval opponent == 1
        if eval iRival == 0 && iStop == 1
            let iRival := 1
        endif
        if eval iRival <= 0 || iRival == 2 || iRival == 3
            MessageEx "Use the table to pick a local opponent."
            SetFunctionValue -4
            return
        endif
        let card := ar_Construct StringMap
        if eval (Call {script('TourCard')} card iRival 1) != 1
            SetFunctionValue -4
            return
        endif
        let rRival := card["actor"]
        if eval iStop != (card["stop"]) || (card["active"]) != 1 || rRival == 0
            MessageEx "This opponent plays at another table."
            SetFunctionValue -4
            return
        endif
        if eval rRival.GetDead || rRival.GetDisabled || rRival.IsInCombat || (rRival.GetParentCell) != (player.GetParentCell)
            MessageEx "%z is unavailable. Check back later." (card["name"])
            SetFunctionValue -4
            return
        endif
        if eval rRival.GetDialogueTarget || rRival.GetSleeping || rRival.GetUnconscious || rRival.GetShouldAttack player
            MessageEx "%z cannot play right now." (card["name"])
            SetFunctionValue -4
            return
        endif
    else
        let iRival := 0
    endif
    if eval iVisitor == 0
        if eval (Call {script('EquipmentInit')}) != 1
            MessageEx "Pool equipment is still settling. Try again in a moment."
            SetFunctionValue -5
            return
        endif
    elseif eval (rTable.GetCollProp (sv_Construct "%e") 8) == 0
''')
    s=change(s,'    let aLP["table"] := rTable',f'''    let aLP["table"] := rTable
    let aLP["tourApron"] := Call {script('TourApron')} rTable
    let aLP["tourAway"] := iVisitor
    let aLP["tourNumber"] := iRival
    let aLP["tourSkill"] := 1''')
    s=change(s,'        let aLP["opponentName"] := "Sunny Smiles"','''        let aLP["opponentName"] := card["name"]
        let aLP["tourSkill"] := card["tier"]''')
    s=change(s,'        let aLP["priorPackage"] := SunnyRef.GetCurrentStablePackage',f'''        let aLP["priorPackage"] := SunnyRef.GetCurrentStablePackage
        if eval iRival > 3
            let aLP["tourDuty"] := Call {script('TourDuty')} iRival (aLP["priorPackage"]) (aLP["priorAIType"])
        endif''')
    s=s.replace('SunnyRef','rRival')
    s=change(s,'MessageEx "Pool: Sunny is busy with another activity."','MessageEx "Pool: this person is busy. Try again later."')
    begin=s.index('    let aRefs[0] := ')
    end=s.index('    let aLP["ballRefs"] :=',begin)
    # A separate set of owned MISC references travels between tour venues.
    s=change(s,s[begin:end],f'''    if eval (Call {script('TourKit')} aRefs iVisitor) != 1
        SetFunctionValue -7
        return
    endif
''')
    s=change(s,'        rRival.AddScriptPackage rPackage','''        PlayerRef.AuxVarSetRef "_FC_TourActor" rRival
        PlayerRef.AuxVarSetRef "_FC_TourAt" rTable
        rRival.AddScriptPackage rPackage''')
    s=change(s,'    let rBall := aLP["cueRef"]','''    if eval iVisitor
        let i := 0
        while i < 16
            let rBall := aRefs[i]
            rBall.Disable
            rBall.MoveTo rTable 0 0 34
            let i += 1
        loop
    endif
    let rBall := aLP["cueRef"]''')
    s=change(s,'    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 1','''    PlayerRef.AuxVarSetRef "_FC_PoolTruceRoom" (rTable.GetParentCell)
    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 1''')
    return change(s,'    CallWhile fnTick fnRunning 3 aLP','    CallWhile fnTick fnRunning 3 aLP\n    SetFunctionValue 1')

def kit():
    s='array_var balls\nint away\nbegin function {balls, away}\n    if eval away\n'
    for i in range(16):
        s+=f'        let balls[{i}] := {form(ESP,BALLS+i)}\n'
    s+='    else\n'
    for i in range(16):
        s+=f'        let balls[{i}] := {form("Filthy Casual Pool Equipment.esp",0x920+i)}\n'
    return s+'    endif\n    SetFunctionValue 1\nend'

def cleanup(s):
    s=change(s,'begin function {}','''ref rRival
ref rVenue
begin function {}
    let rRival := PlayerRef.AuxVarGetRef "_FC_TourActor"
    let rVenue := PlayerRef.AuxVarGetRef "_FC_TourAt"
    if eval rRival == 0
        let rRival := SunnyRef
    endif
    if eval rVenue == 0
        let rVenue := StringToRef "00107D7B"
    endif''')
    a=s.index('    let rPackage :=')
    s=s[:a]+s[a:].replace('SunnyRef','rRival')
    s=change(s,'let aRelease["table"] := StringToRef "00107D7B"','let aRelease["table"] := rVenue')
    return change(s,'    Print "FC Pool release: complete"','''    PlayerRef.AuxVarErase "_FC_TourActor"
    PlayerRef.AuxVarErase "_FC_TourAt"
    Print "FC Pool release: complete"''')

def generate(rooms,people,base):
    # The files needed here are our own installed UDFs. No upstream scripts
    # or unselected modules are taken from other profiles.
    def read(name):
        return base[UDF+name+'.txt'].decode('ascii').replace('\r\n','\n')
    out={}
    def add(name,data):
        path=ACTIVATE if name=='Activate' else UDF+name+'.txt'
        raw=(data.rstrip()+'\n').encode('ascii')
        check(path not in out and len(raw)<15872,(name,len(raw)))
        check(data.count('begin function {')==1 and data.strip().endswith('end'),name)
        out[path]=raw
    for series in (shifts,ledgers,cards,menus,actions):
        for name,data in series(rooms,people):add(name,data)
    add('TourAward',(HERE/'TourAward.txt').read_text())
    add('TourKit',kit())
    add('Start',prepare_start(read('Start')))
    add('ReleaseSunny',cleanup(read('ReleaseSunny')))
    add('Init',change(read('Init'),'    Print "FC Pool init begin"',f'''    PlayerRef.AuxVarErase "{TEMP}Table"
    PlayerRef.AuxVarErase "{TEMP}Next"
    PlayerRef.AuxVarErase "{TEMP}Challenger"
    Print "FC Pool init begin"'''))
    add('SunnyTopic',change(read('SunnyTopic'),'    PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 2',f'''    PlayerRef.AuxVarSetRef "{TEMP}Table" ({TABLE})
    PlayerRef.AuxVarSetFlt "{TEMP}Next" 1
    PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 2'''))
    close=change(read('Close'),'            Call (aLP["equipmentMotion"]) rObject 2','''            if eval aLP["tourAway"]
                rObject.Disable
            else
                Call (aLP["equipmentMotion"]) rObject 2
            endif''')
    close=change(close,'    MessageEx "Stepped away from the table."','''    if eval (aLP["finished"]) == 0
        MessageEx "Stepped away from the table."
    endif''')
    add('Close',close)
    add('EquipmentReturn',change(read('EquipmentReturn'),'    let rTable := aLP["table"]','''    if eval aLP["tourAway"]
        if eval rObject
            rObject.Disable
            SetFunctionValue 1
        endif
        return
    endif
    let rTable := aLP["table"]'''))
    tick=change(read('Tick'),'MessageEx "Pool: Sunny wins."','MessageEx "Pool: %z wins." (aLP["opponentName"])')
    add('Tick',change(tick,'MessageEx "Pool: Sunny\'s turn."','MessageEx "Pool: %z to shoot." (aLP["opponentName"])'))
    add('SunnyTick',change(read('SunnyTick'),'MessageEx "Pool: Sunny has no shot from there. Your turn."',
          'MessageEx "Pool: %z has no shot. Your turn." (aLP["opponentName"])'))
    return out
