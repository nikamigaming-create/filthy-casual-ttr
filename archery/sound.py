"""Original dry, short mechanical Foley for the game and the range."""
from .mesh import DATA,np,PI
import wave
from wastes.crosscountry.records import P,SELF,sub,rec,group

NAMES=['Pluck','Nock','Catch','Load','Loose','Cross','Strike','Bell','Prize','Scrape','Dry','Switch']

def waveforms():
    sr=44100
    rng=np.random.default_rng(901)
    def render(name,notes):
        total=max(t+min(1.,d*7) for t,_,d,_,_ in notes)
        t=np.arange(int(total*sr))/sr
        y=np.zeros(len(t))
        for start,hz,decay,level,bend in notes:
            u=np.maximum(0,t-start)
            if hz:
                s=np.sin(2*PI*(hz*u+bend*.015*(1-np.exp(-u/.015))))
            else:
                raw=rng.standard_normal(len(t))
                s=np.convolve(raw,np.ones(int(bend))/np.sqrt(bend),'same')
            y+=level*np.exp(-u/decay)*np.minimum(1,850*u)*s
        y+=np.roll(y,1120)*.048+np.roll(y,1834)*.055
        y[:20]=0
        y=np.tanh(y)*np.minimum(1,(total-t)*100)
        out=DATA/'sound/fx/FilthyCasual/Archery'
        out.mkdir(parents=True,exist_ok=True)
        with wave.open(str(out/(name+'.wav')),'wb') as f:
            f.setparams((1,2,sr,0,'NONE','NONE'))
            f.writeframes((np.clip(y,-1,1)*27800).astype('<i2').tobytes())
    for j,key in enumerate(NAMES):
        if j in (4,5):
            f=108 if j==4 else 139
            notes=[(0,0,.017,.36,14),(.001,82,.066,.57,147),(.012,0,.059,.11,3),(.036,50,.072,.21,14)]
            notes.extend((.006,h*f,.114/h**.45,.61/h,74*h) for h in (1,2,3,5,9))
            if j==5:notes.extend([(0,0,.012,.58,2),(.018,2295,.045,.18,327),(.093,487,.037,.21,147)])
        elif j==6:
            notes=[(0,0,.021,.75,7),(.003,66,.082,.8,94),(.004,126,.042,.46,141),(.016,213,.075,.18,-32),(.021,0,.032,.12,3)]
        elif j in (7,8):
            notes=[(0,0,.006,.24,4)]
            for n,hz in enumerate([867] if j==7 else [582,734,872,1164]):
                notes.extend((n*.134,m*hz,.21/m**.6,.39/m,0) for m in (1,2.06,2.64,4.23))
        elif j in (0,9):
            notes=[(0,0,.076,.18,9),(.022,0,.055,.104,2),(.012,461,.031,.076,537),(.087,0,.02,.065,3)]
            if j==9:notes.extend((.03*n,389+68*n,.038,.088,54) for n in range(4))
        else:
            f={1:449,2:790,3:298,10:195,11:583}[j]
            notes=[(0,0,.006,.31,6),(.004,f,.024,.29,215),(.001,f*3,.025,.11,36),
                   (.023,0,.008,.34,4),(.025,f*.51,.024,.27,17)]
            if j in (2,3):notes.extend([(.071,0,.012,.39,3),(.07,167,.031,.45,120),(.072,2281,.048,.13,0)])
        render(key,notes)

def sounds():
    waveforms()
    payload=bytearray()
    for i,key in enumerate(NAMES):
        s=sub('EDID','FCASound'+key)+sub('OBND',bytes(12))
        s+=sub('FNAM','fx\\FilthyCasual\\Archery\\'+key+'.wav')
        s+=sub('SNDD',P('<BBbBIHBB12H',15,16,0,0,64,230 if i in (4,5,6) else 355,0,0,100,65,30,7,0,70,24,0,0,0,0,0))
        payload+=rec('SOUN',SELF+0x890+i,s)
    return group('SOUN',0,payload)
