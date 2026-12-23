"""Local voice takes and original music for the first-person playable races short."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
WORK = ROOT / 'work/race-showcase'
VOICE = WORK / 'voice'
# A different delivery for the dry Protectron interjection.
CAST = {
    'host': ('am_michael','am_puck',.28,1.03),
    'grit': ('am_fenrir','am_adam',.3,.96),
    'news': ('am_michael','am_echo',.25,.985),
    'bot': ('am_onyx','am_santa',.27,.98),
    'dispatch': ('af_kore','af_heart',.29,.985),
    'ash': ('am_echo','am_eric',.22,.97),
    'brick': ('am_santa','am_fenrir',.38,.94),
    'story': ('am_michael','am_fenrir',.44,.965),
}
LINES = {
    'anything': 'Now you can become anything.',
    'start': 'In Fallout Three, pick your race before you can even walk.',
    'bear': 'A baby Protectron? Go on. Reach for that teddy bear.',
    'birthday': 'Now you’re ten. Look down! Same claws. Brand-new Vault suit.',
    'capital': 'Out in the Capital Wasteland, try surviving a firefight as a ghoul.',
    'hp': 'Watch my health in this radioactive spring. The radiation actually heals me.',
    'special': 'As a ghoul, endurance goes up. Perception takes a hit.',
    'mirror': 'Starting in New Vegas? At the Reflectron, move the right stick, then tap A.',
    'badges': 'Those little badges show what you gain, and what you give up.',
    'muscle': 'Super mutants trade two points of intelligence for two points of strength.',
    'fixed': 'Mutants and robots have fixed faces. And forget the haircut.',
    'steel': 'Both shrug off radiation. A Protectron gets extra armor, at the cost of charisma.',
    'reply': 'I am extremely charming.',
    'doc': 'Coming from Vault one oh one? At Doc’s, the Laser Grafter only edits your face.',
    'gear': 'Grown up and on foot? Open Filthy. Gear. Player Race. Then close your Pip-Boy.',
    'confirm': 'Pick a race. Hit Next, Done, and Yes to make it stick.',
    'close': 'Two wastelands. Who are you gonna be?',
}

STORY = {
    'trailer': ('story','Three couriers. Same delivery. Six ways it ends.'),
    'begin': ('story','In Vault one oh one, Dad said we could grow up to be anything.'),
    'nursery': ('story','Tin. Brick. Ash. Three boys, reaching for the same bear.'),
    'tin': ('story','Tin.'),
    'brick': ('story','Brick.'),
    'ash': ('story','And Ash.'),
    'teddy': ('story','Three boys. All reaching for the same teddy bear.'),
    'candles': ('story','Ten candles. One wish each.'),
    'tin-wish': ('bot','I wanted to fix things.'),
    'brick-wish': ('brick','I wanted out.'),
    'ash-wish': ('ash','Me? I just wanted to see the sky.'),
    'exam': ('story','By sixteen, we’d outgrown the suits. They gave us a test to tell us who we’d be.'),
    'leave': ('story','At nineteen, Dad disappeared. We had our answer.'),
    'address': ('dispatch','Courier Six, do you copy?'),
    'order': ('dispatch','One platinum chip. Deliver to the Lucky Thirty-Eight.'),
    'east': ('story','First stop. Megaton.'),
    'wire': ('bot','There were children in that town.'),
    'wire2': ('bot','I fixed it.'),
    'pay': ('story','Brick got a better offer. A room at the top of the world.'),
    'view': ('brick','He said I’d love the view.'),
    'last': ('ash','Tell Dad I saw it.'),
    'miss': ('dispatch','Six? Come in, Six.'),
    'west': ('story','Same three couriers. Same deal. Take the other road.'),
    'wake': ('story','Tin took one to the head outside Goodsprings.'),
    'spark': ('bot','Reboot successful. Where’s my hat?'),
    'arena': ('story','Brick found a place where they paid him to hit things.'),
    'champ': ('brick','Next.'),
    'rad': ('story','Back east, Ash never made it. Out here, the radiation stitched him back together.'),
    'sky': ('ash','You should see the sky out here, Dad.'),
    'done': ('dispatch','Delivery confirmed.'),
    'tag': ('story','Now you can become anything. Who will you be?'),
    'cc': ('host','Choose at birth in Fallout Three, or use the Reflectron in New Vegas. Right stick. Tap A.'),
    'faces': ('host','Robots and mutants keep their faces. If you came from the Vault, Doc can’t change your race.'),
    'shortcut': ('host','On the Pip-Boy, hold right trigger and tap right grip.'),
    'switch': ('host','As an adult on foot, choose Player Race under Gear. Close the Pip-Boy to open the mirror.'),
    'metal': ('host','All three absorb radiation. Tin trades charisma for armor.'),
    'retort': ('bot','I am extremely charming.'),
}
LINES.update({key:line for key,(_,line) in STORY.items()})


def save_audio(path, array, rate):
    import numpy as np
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1 if array.ndim==1 else array.shape[1])
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(np.int16(np.clip(array,-.999,.999)*32767).tobytes())


def narrate(casting=False):
    from wastes.crosscountry.cast import actor
    import numpy as np
    VOICE.mkdir(exist_ok=True,parents=True)
    engine=actor()
    takes={}
    script=({k:'Now you can become anything. A baby Protectron?' for k in CAST} if casting else LINES)
    for name,words in script.items():
        who=name if casting else STORY.get(name,('bot' if name=='reply' else 'host',None))[0]
        a,b,blend,speed=CAST[who]
        voice=engine.voices[a]*(1-blend)+engine.voices[b]*blend
        line=words.replace('’',"'").replace('tap A.', "tap 'A'.").replace('Protectron','Protect-ron')
        phonemes=engine.tokenizer.phonemize(line,'en-us')
        digest=hashlib.sha256(repr((CAST[who],phonemes)).encode()).hexdigest()
        file=VOICE/(name+'.wav')
        token=file.with_suffix('.key')
        if not file.exists() or not token.exists() or token.read_text()!=digest:
            raw,rate,_=engine.create_timed(phonemes,voice,speed=speed,is_phonemes=True,
                                           sentence_pause=.205,clause_pause=.096)
            minimum=.2 if name in ('tin','brick','ash') else .7
            if rate!=24000 or not np.isfinite(raw).all() or len(raw)<minimum*rate:raise ValueError(name)
            nz=np.flatnonzero(abs(raw)>.0025)
            raw=raw[max(0,nz[0]-600):nz[-1]+1600]
            save_audio(file,raw*(.84/max(abs(raw))),rate)
            token.write_text(digest)
        with wave.open(str(file),'rb') as f:
            t=f.getnframes()/f.getframerate()
        takes[name]=t
        print(name,round(t,2),flush=True)
    (VOICE/('audition.json' if casting else 'times.json')).write_text(json.dumps(takes,indent=2))


if __name__=='__main__':
    narrate('--casting' in sys.argv)
