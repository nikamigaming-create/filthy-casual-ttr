"""Local RPG rewards. Preserve the owned cue model and handling."""
import struct
from equipment_assets import group, record, sub, z, master_records


def generate(master):
    tag,original=master_records(master,{0x4346})[0x4346]
    if tag!=b"WEAP" or original[b"FULL"].rstrip(bytes(1))!=b"Pool Cue" or len(original[b"DATA"])!=15:
        raise ValueError("Unknown cue layout")
    prizes=[]
    for i,(level,damage) in enumerate((("Rookie",16),("Regular",20),("Shark",25))):
        stats=bytearray(original[b"DATA"])
        struct.pack_into("<H",stats,12,damage)
        fields=dict(original)
        fields[b"EDID"]=z("FCSunny"+level+"Cue")
        fields[b"FULL"]=z("Sunny's "+level+" Cue")
        fields[b"DATA"]=bytes(stats)
        body=b"".join(sub(key.decode(),value) for key,value in fields.items())
        prizes.append(record("WEAP",0x01000800+i,body))
    header=sub("HEDR",struct.pack("<fII",1.34,4,0x803))+sub("MAST",z("FalloutNV.esm"))+sub("DATA",bytes(8))
    return record("TES4",0,header)+group(b"WEAP",0,b"".join(prizes))


def allow_prize_cues(script):
    """Extend only the pool entry guard, keeping other equipped items excluded."""
    if "FCSunnyPrize" in script:
        return script
    check='    if eval player.IsWeaponOut && (player.GetEquippedObject 5) != (StringToRef "00004346")'
    fallback='    if eval (player.GetItemCount (StringToRef "00004346")) <= 0'
    if script.count(check)!=1 or script.count(fallback)!=1:
        raise ValueError("Unknown pool start script")
    script=script.replace("int opponent","int opponent\nint FCSunnyPrize\nref currentCue",1)
    guard=['    let currentCue := player.GetEquippedObject 5','    if eval currentCue']
    for tier in range(3):
        guard.extend([f'        if eval currentCue == (GetFormFromMod "Filthy Sunny Stakes.esp" "00080{tier}")',
                      '            let FCSunnyPrize := 1','        endif'])
    guard.extend(['    endif',check+' && FCSunnyPrize == 0'])
    # Distinguish early entry guards from later equipment/actor ownership failures.
    for code,reason in enumerate(('*_FC_PoolActive','player.IsInCombat','player.IsWeaponOut','SunnyRef.GetDead','EquipmentInit.txt'),1):
        offset=script.index('        return',script.index(reason))
        script=script[:offset]+f'        SetFunctionValue -{code}\n'+script[offset:]
    return script.replace(check,'\n'.join(guard)).replace(fallback,fallback+' && FCSunnyPrize == 0')
