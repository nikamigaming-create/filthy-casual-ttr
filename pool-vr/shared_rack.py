"""Build the opt-in two-seat scripts before either Tour overlay.

Use ordinary TTWVR game globals. Send the input to an action once. The
engines independently simulate it, keeping a short numbered scorecard.
Never transfer per-frame state, poll files or open a second transport.
"""
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent/'shared'
STAKES='Pool/Filthy Sunny Stakes.esp'
ROOT='Pool/NVSE/user_defined_functions/FilthyCasualPool/'
FIELDS=('Rack','Beat','Site','Closed')
SLOTS=16
COLUMNS=('Ticket','X','Y','Stamp','Seen')
NAMES=(['FCProspectorTableMode','FCProspectorTableRack']+
       ['FCLink'+side+f for side in ('Host','Guest') for f in FIELDS]+
       [f'FCLinkPlay{i:02}{f}' for i in range(SLOTS) for f in COLUMNS])


def journal(write):
    """Each entry is used by at most one player and acknowledged by the other.

    Editor IDs must be compiled into the UDF. Avoid computing a runtime
    plugin index or rewriting the same quest variable for every stroke.
    """
    rows=['array_var aLP','int slot','int op','begin function {aLP,slot,op}']
    for i in range(SLOTS):
        name=f'FCLinkPlay{i:02}'
        rows.append('    '+('elseif' if i else 'if')+' eval slot == '+str(i))
        rows.append('        if eval op == 1')
        for col in ('X','Y','Stamp','Ticket'):
            a,b=name+col,'aLP["link'+col+'"]'
            dst,src=(a,b) if write else (b,a)
            rows.append(f'            let {dst} := {src}')
        rows.append('        else')
        if write:rows.append(f'            let {name}Seen := aLP["linkSeen"]')
        else:rows.append(f'            let aLP["linkSeen"] := {name}Seen')
        rows.append('        endif')
    return '\n'.join(rows+['    endif','end'])


def globals_for(data):
    if (data[:4]!=b'TES4' or data[24:28]!=b'HEDR' or
        struct.unpack_from('<II',data,34)!=(4,0x803)):
        raise ValueError('Unknown Sunny Stakes revision')
    def sub(t,b):return t+struct.pack('<H',len(b))+b
    body=b''
    for i,name in enumerate(NAMES):
        fields=sub(b'EDID',name.encode()+b'\0')+sub(b'FNAM',b'f')+sub(b'FLTV',b'\0'*4)
        body+=struct.pack('<4sIIIIHH',b'GLOB',len(fields),0,0x01000803+i,0,15,0)+fields
    group=struct.pack('<4sI4siHHHH',b'GRUP',len(body)+24,b'GLOB',0,0,0,0,0)+body
    head=24+struct.unpack_from('<I',data,4)[0]
    return data[:34]+struct.pack('<II',5+len(NAMES),0x803+len(NAMES))+data[42:head]+group+data[head:]


def sides(text):
    while '    ; each side\n' in text:
        before,rest=text.split('    ; each side\n',1)
        branch,after=rest.split('    ; end sides\n',1)
        def one(a,b):
            return ''.join('    '+l if l.strip() else l for l in
                           branch.replace('@us',a).replace('@them',b).splitlines(keepends=True))
        text=before+'    if eval role == 1\n'+one('Host','Guest')+'    else\n'+one('Guest','Host')+'    endif\n'+after
    return text


def install(files):
    files[STAKES]=globals_for(files[STAKES])
    def add(name,s):
        data=(s.rstrip()+'\n').encode('ascii')
        if len(data)>=15872 or b'@us' in data or b'@them' in data:raise ValueError(name)
        files[ROOT+name+'.txt']=data
    def patch(name,old,new):
        raw=files[ROOT+name+'.txt'].decode('ascii').replace('\r\n','\n')
        if raw.count(old)!=1:raise ValueError((name,old[:64]))
        add(name,raw.replace(old,new))
    add('TableRead',journal(False))
    add('TableWrite',journal(True))
    for n in ('TableVisit','TableSeat','TableId','TableBegin','TableLink','TableStep','TableLeave','TableTimer','TableCooling'):
        raw=(HERE/(n+'.txt')).read_text(encoding='ascii')
        add(n,sides(raw.replace('@lanes',str(SLOTS)).replace('@times',' '.join(['0']*SLOTS))))
    patch('Init','    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 0','''    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 0
    PlayerRef.AuxVarSetFlt "*_FC_PoolLinkRest" 0''')
    # Leave local and league menu choices in the same order.
    patch('ChooseMode','            PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 4',
          '            MessageBoxExAlt (CompileScript "FilthyCasualPool/TableSeat.txt") "TWO PLAYERS|Pass the headset|Host TTWVR rack|Join TTWVR rack|Cancel"')
    patch('Start','begin function {opponent}', '''int linkSeat
int linkSite
int linkRest
ref linkBegin
begin function {opponent}
    if eval opponent == 12 || opponent == 13
        let linkSeat := opponent - 11
        let opponent := 3
    endif''')
    patch('Start','    let aLP := ar_Construct StringMap','''    if eval linkSeat
        let linkRest := Floor ((PlayerRef.AuxVarGetFlt "*_FC_PoolLinkRest") + 0.99999)
        if eval linkRest > 0
            MessageEx "TTWVR: next shared rack in %.0f seconds. Local play is open." linkRest
            return
        endif
        let linkSite := Call (CompileScript "FilthyCasualPool/TableId.txt") rTable
        if eval linkSite < 1 || (player.GetDistance rTable) > 700
            MessageEx "Step up to a supported table."
            return
        endif
        if eval linkSeat == 2
            if eval FCProspectorTableMode != 4 || FCLinkHostRack != FCProspectorTableRack || FCLinkHostSite != linkSite || FCLinkHostClosed == FCProspectorTableRack || FCLinkGuestRack == FCProspectorTableRack
                MessageEx "No open TTWVR rack at this table. Have your partner host one."
                return
            endif
        endif
    endif
    let aLP := ar_Construct StringMap
    let aLP["linkSeat"] := linkSeat
    let aLP["linkCanAct"] := linkSeat == 0
    if eval linkSeat
        let linkBegin := CompileScript "FilthyCasualPool/TableBegin.txt"
        let aLP["linkPoll"] := CompileScript "FilthyCasualPool/TableLink.txt"
        let aLP["linkStep"] := CompileScript "FilthyCasualPool/TableStep.txt"
        let aLP["linkLeave"] := CompileScript "FilthyCasualPool/TableLeave.txt"
        let aLP["linkRead"] := CompileScript "FilthyCasualPool/TableRead.txt"
        let aLP["linkWrite"] := CompileScript "FilthyCasualPool/TableWrite.txt"
        let aLP["linkTimer"] := CompileScript "FilthyCasualPool/TableTimer.txt"
        let aLP["linkCooling"] := CompileScript "FilthyCasualPool/TableCooling.txt"
        if eval (aLP["linkTimer"]) == 0 || (aLP["linkCooling"]) == 0
            MessageEx "Shared pool timer unavailable."
            return
        endif
        if eval (aLP["linkRead"]) == 0 || (aLP["linkWrite"]) == 0
            MessageEx "Shared pool scorecard unavailable."
            return
        endif
        if eval linkBegin == 0 || (aLP["linkPoll"]) == 0 || (aLP["linkStep"]) == 0 || (aLP["linkLeave"]) == 0
            MessageEx "Shared pool scripts unavailable."
            return
        endif
    endif''')
    patch('Start','    CallWhile fnTick fnRunning 3 aLP','''    if eval linkSeat
        Call linkBegin aLP linkSite
    endif
    CallWhile fnTick fnRunning 3 aLP''')
    patch('Tick','    DispatchEvent "FC:PoolFrame" aLP','''    if eval aLP["linkSeat"]
        Call (aLP["linkPoll"]) aLP dt
        if eval aLP["vrEnd"]
            Call (aLP["close"]) aLP
            return
        endif
    endif
    DispatchEvent "FC:PoolFrame" aLP''')
    patch('Tick','            if eval aLP["inhand"]\n                let valid := Call','''            if eval aLP["linkSeat"]
                Call (aLP["linkStep"]) aLP
            endif
            if eval aLP["inhand"]
                let valid := Call''')
    patch('Close','    DispatchEvent "FC:PoolClose" aLP','''    if eval aLP["linkSeat"]
        Call (aLP["linkLeave"]) aLP
    endif
    DispatchEvent "FC:PoolClose" aLP''')
    patch('MatchPhysics','    if eval (aLP["mode"]) == 1 || (aLP["turn"]) == 0',
          '    if eval (aLP["mode"]) == 1 || ((aLP["linkSeat"]) == 0 && (aLP["turn"]) == 0) || (aLP["linkSeat"]) == (aLP["turn"]) + 1')
