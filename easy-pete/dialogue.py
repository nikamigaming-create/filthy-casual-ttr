"""Four new, skippable player choices. No overrides or changes to Pete's NPC."""
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/easy-pete'
PLUGIN='FCEasyPeasy.esp'
VOICE=Path('sound/voice')/PLUGIN/'MaleOld02'
QUEST=0x104C66  # VFreeformGoodsprings
PETE=0x104C7F
CANCEL=0x104DE1  # Goodsprings: Never mind.
LINE=0x01000808
OPTIONS=(
    ('FCEasyPeteAlive','Pete? I thought they scrapped you.',"I'm back, baby!"),
    ('FCEasyPeteForty','How much of you is still Easy Pete?', "I'm 40% Pete!"),
    ('FCEasyPeteStrip',"What's your big plan now?","I'll build my own Strip! With blackjack! And hookers! Ha ha ha!"),
    ('FCEasyPeteChair',"You haven't even left that chair.","Bite my shiny metal ass!"),
)

MATCH=OPTIONS+(
    ('FCEasyPeteBreak','Break',"You call that a break?"),
    ('FCEasyPeteMaths','Bank shot',"I'm not cheating. I'm calculating."),
    ('FCEasyPeteNines','Corner pocket',"Nine in the corner."),
    ('FCEasyPeteBoast','Winner',"That's right, meatbags!"),
    ('FCEasyPeteAgain','Rematch',"Best two out of three?"),
)

def topic_id_for(i):
    return 0x01000800+2*i+(8 if i>=4 else 0)

def stem(i):
    topic=MATCH[i][0].lower()
    assert len(topic)==15
    return 'vfreeformg_%s_%08x_1'%(topic,(topic_id_for(i)&0xffffff)+1)

def u(x):
    return struct.pack('<I',x)
def sub(tag,data):
    if isinstance(data,str):data=data.encode('cp1252')+b'\0'
    if isinstance(data,int):data=u(data)
    return struct.pack('<4sH',tag.encode(),len(data))+data
def rec(tag,form,payload):
    # INFO must explicitly advertise compiled result scripts to the loader.
    flags=0x2000 if tag=='INFO' else 0
    return struct.pack('<4sIIIIHH',tag.encode(),len(payload),flags,form,0,15,0)+payload
def group(label,kind,payload):
    return struct.pack('<4sI4siQ',b'GRUP',len(payload)+24,label,kind,0)+payload

def set_line(number):
    # INFO start/end result scripts. Only the private short is touched.
    # Set <global ref 1> to a single digit literal.
    if number not in range(10):raise ValueError(number)
    code=struct.pack('<HHcHH',0x15,7,b'G',1,2)+f' {number}'.encode()
    return (sub('SCHR',struct.pack('<4IHH',0,1,len(code),0,0,1))+sub('SCDA',code)+
            sub('SCTX',f'set FCEPPeteLine to {number}'.encode())+sub('SCRO',LINE))

def build(folder=BUILD,options=OPTIONS):
    # The original quest is running in existing saves. Top-level flag only on the
    # opener, other topics are reachable through choices (TCLT) and allow a return.
    header=rec('TES4',0,sub('HEDR',struct.pack('<fII',1.34,3+len(options)*3,max(0x809,(topic_id_for(len(options)-1)&0xffffff)+2)))+
               sub('CNAM','Filthy Casuals')+sub('SNAM','Easy Peasy Robot | Goodsprings')+
               sub('MAST','FalloutNV.esm')+sub('DATA',bytes(8)))
    marker=rec('GLOB',LINE,sub('EDID','FCEPPeteLine')+sub('FNAM',b's')+sub('FLTV',struct.pack('<f',0)))
    body=b''
    for i,(topic,prompt,response) in enumerate(options):
        topic_id=topic_id_for(i)
        body+=rec('DIAL',topic_id,sub('EDID',topic)+sub('QSTI',QUEST)+sub('FULL',prompt)+
                  sub('PNAM',struct.pack('<f',180 if not i else 80))+sub('DATA',bytes([0,0 if i else 2])))
        info=sub('DATA',bytes(4))+sub('QSTI',QUEST)
        info+=sub('TRDT',struct.pack('<IIIB3xIB3x',1 if i==3 else 5,65,0,1,0,1))
        info+=sub('NAM1',response)+sub('NAM2','')+sub('NAM3','')
        # Subject.GetIsID GSEasyPete == 1. Keep the existing voice type.
        info+=sub('CTDA',struct.pack('<IfIIIII',0,1.,72,PETE,0,0,0))
        if i+1<len(OPTIONS):
            info+=sub('TCLT',topic_id+2)+sub('TCLT',CANCEL)
        info+=set_line(i+1)+sub('NEXT',b'')+set_line(0)+sub('ANAM',PETE)
        body+=group(u(topic_id),7,rec('INFO',topic_id+1,info))
    folder.mkdir(parents=True,exist_ok=True)
    (folder/PLUGIN).write_bytes(header+group(b'GLOB',0,marker)+group(b'DIAL',0,body))

if __name__=='__main__':
    build()
