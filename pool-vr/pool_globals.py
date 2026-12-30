"""Prospector Saloon table state using only native game globals."""
import struct

def stage(mod):
    esp=mod/'Filthy Sunny Stakes.esp'
    raw=esp.read_bytes()
    if raw[:4]!=b'TES4' or raw[24:28]!=b'HEDR':raise ValueError('Expected pool add-on')
    if struct.unpack_from('<II',raw,34)!=(4,0x803):raise ValueError('Unexpected stakes version')
    def sub(tag,b):return tag+struct.pack('<H',len(b))+b
    names=['TableMode','TableRack','CueVelocityX','CueVelocityY','ShotNumber']
    records=b''
    for i,name in enumerate(names):
        body=sub(b'EDID',b'FCProspector'+name.encode()+b'\0')+sub(b'FNAM',b'f')+sub(b'FLTV',struct.pack('<f',0.0))
        records+=struct.pack('<4sIIIIHH',b'GLOB',len(body),0,0x01000803+i,0,15,0)+body
    group=struct.pack('<4sI4siHHHH',b'GRUP',len(records)+24,b'GLOB',0,0,0,0,0)+records
    files={esp:raw[:34]+struct.pack('<II',5+len(names),0x803+len(names))+raw[42:]+group}
    root=mod/'NVSE/user_defined_functions/FilthyCasualPool'
    def replace(name,marker,replacement):
        p=root/(name+'.txt')
        s=(files.get(p) or p.read_bytes()).replace(b'\r\n',b'\n')
        if s.count(marker.encode())!=1:raise ValueError(name)
        files[p]=s.replace(marker.encode(),replacement.encode())
    def before(name,marker,addition):
        replace(name,marker,addition+marker)
    files[root/'TableVisit.txt']=b'''int localRequest
ref tbl
begin function {}
    let localRequest := PlayerRef.AuxVarGetFlt "*_FC_PoolRequest"
    if eval localRequest
        SetFunctionValue localRequest
        return
    endif
    if eval (PlayerRef.AuxVarGetFlt "*_FC_PoolActive") || MenuMode || player.IsInCombat || player.GetDead
        return
    endif
    if eval FCProspectorTableMode == 4 && FCProspectorShotNumber == 0 && FCProspectorTableRack > (PlayerRef.AuxVarGetFlt "*_FC_LastTableRack")
        let tbl := StringToRef "00107D7B"
        if eval (tbl.GetParentCell) == (player.GetParentCell) && (player.GetDistance tbl) < 300
            PlayerRef.AuxVarSetFlt "*_FC_JoiningRack" FCProspectorTableRack
            PlayerRef.AuxVarSetFlt "*_FC_LastTableRack" FCProspectorTableRack
            SetFunctionValue 4
        endif
    endif
end
'''
    before('Init','    Print "FC Pool init begin"', '''    PlayerRef.AuxVarSetFlt "*_FC_LastTableRack" FCProspectorTableRack
    PlayerRef.AuxVarSetFlt "*_FC_JoiningRack" 0
''')
    before('Start','    CallWhile fnTick fnRunning 3 aLP','''    if eval opponent == 3 && rules == 0
        if eval FCProspectorTableRack == 0 || (PlayerRef.AuxVarGetFlt "*_FC_JoiningRack") != FCProspectorTableRack
            let FCProspectorShotNumber := 0
            let FCProspectorTableMode := 4
            let FCProspectorTableRack += 1
        endif
        let aLP["visitor"] := (PlayerRef.AuxVarGetFlt "*_FC_JoiningRack") == FCProspectorTableRack
        PlayerRef.AuxVarSetFlt "*_FC_LastTableRack" FCProspectorTableRack
        PlayerRef.AuxVarSetFlt "*_FC_JoiningRack" 0
        let aLP["tableRack"] := FCProspectorTableRack
    endif
''')
    # The visitor and host control opposite turns. A late update must
    # never replay our own shot or consume an event from an older rack.
    before('Tick','            if eval aLP["inhand"]\n                let valid := Call', '''            if eval (aLP["mode"]) == 4 && (aLP["rules"]) == 0
                if eval (aLP["tableRack"]) != FCProspectorTableRack || (aLP["visitor"]) != (aLP["turn"]) || FCProspectorTableMode != 4
                    let aLP["vrShot"] := 0
                    let aLP["vrPlace"] := 0
                endif
            endif
''')
    before('Tick','            elseif eval (aLP["vrShot"]) > 0','''            elseif eval (aLP["mode"]) == 4 && (aLP["rules"]) == 0 && FCProspectorTableMode == 4 && (aLP["visitor"]) != (aLP["turn"]) && (aLP["tableRack"]) == FCProspectorTableRack && FCProspectorShotNumber == (aLP["shots"]) + 1
                Call (aLP["shotStart"]) aLP
                let cue[2] := FCProspectorCueVelocityX
                let cue[3] := FCProspectorCueVelocityY
                let aLP["moving"] := 1
                let aLP["shots"] += 1
                let aLP["shotSound"] := 1
''')
    # NVSE arrays can keep more precision than a shared float global.
    # Both engines must start from exactly the same impulse, including
    # after the visitor takes the cue. Neither engine sends ball positions.
    local='''                let cue[2] := (aLP["vrNX"]) * (aLP["vrShot"])
                let cue[3] := (aLP["vrNY"]) * (aLP["vrShot"])
'''
    replace('Tick',local,'''                if eval (aLP["mode"]) == 4 && (aLP["rules"]) == 0 && (aLP["tableRack"]) == FCProspectorTableRack
                    let FCProspectorCueVelocityX := (aLP["vrNX"]) * (aLP["vrShot"])
                    let FCProspectorCueVelocityY := (aLP["vrNY"]) * (aLP["vrShot"])
                    let cue[2] := FCProspectorCueVelocityX
                    let cue[3] := FCProspectorCueVelocityY
                    let FCProspectorShotNumber := (aLP["shots"]) + 1
                else
                    let cue[2] := (aLP["vrNX"]) * (aLP["vrShot"])
                    let cue[3] := (aLP["vrNY"]) * (aLP["vrShot"])
                endif
''')
    before('Close','    DispatchEvent "FC:PoolClose" aLP','''    if eval (aLP["mode"]) == 4 && (aLP["rules"]) == 0 && (aLP["tableRack"]) == FCProspectorTableRack
        let FCProspectorTableMode := 0
    endif
''')
    return files
