"""Generate one continuous, original voice performance locally. No input audio."""
from pathlib import Path
import os,sys,time
import torch
import soundfile as sf
from qwen_tts import Qwen3TTSModel

ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'build/pete-voice-tools/design'
DEST=ROOT/'work/easy-pete'
TAKE=("I'm back, baby! ... I'm forty percent Pete! ... "
      "I'll build my OWN Strip! With blackjack! And hookers! Ha ha ha ha! ... "
      "Bite my shiny metal ass! ... You call that a break? ... "
      "I'm not cheating. I'm calculating. ... Nine in the corner. ... "
      "That's right, meatbags! ... Best two outta three?")
STYLE=[
    "A male wisecracking cartoon robot, a loud, swaggering New York street hustler in his forties. Very expressive, rich mid-low baritone with a funny gritty, buzzy, pinched nasal growl and a huge crooked smile in his voice. Punch every joke like a drunk vaudeville comic, savor the vowels and laugh out loud. American English, natural timing, clean dry dialogue.",
    "American male animated comedy character with a tough Brooklyn accent. Loud, grouchy and wry. His extremely distinctive deep, rough, metallic, slightly congested and gravelly voice rises up and down wildly in pitch as he boasts and laughs. Emphasize the last word of each retort. Real acting. Leave little silences between lines. Clear close studio sound.",
    "This is an adult male voice actor playing a cocky old tin robot in an outrageous cartoon comedy. A full, chesty, brassy medium-deep register with a hard nasal edge, a very prominent rasp and a sneer. Broad working class New Jersey American accent, mischievous and sarcastic, animated with sudden changes of emphasis and a big belly laugh. Take a breath between punchlines. No narration or background.",
    "Sarcastic cartoon bartender, a middle-aged man with a gruff bourbon-soaked voice, unusually strong nasal resonance and a bright sharp New York twang. His lower register has a gritty fry and a smiling growl. A cocky wise guy prone to rowdy laughter. Perform the lines with gusto and a blustery shameless swagger. Clean dry speech.",
    "Animated comedy dialogue. One very theatrical, brash, cigar-chewing American man in his fifties, with a loud, thick, buzzing, gravelly low baritone, almost like a talking trombone. Heavy Bronx accent with a prominent nasal honk, a rasp and a grin. Getting more and more excited. Big angry emphasis on punch lines, hilarious raucous laughter. High quality dry studio sound, no music.",
    "Middle-aged American male actor playing a greedy retro tin robot in a fast funny cartoon. Gritty, deep, extremely nasal New York growl, naturally raspy. A wiseguy with an abrasive, swaggering voice. Very energetic and charismatic. Act out every sentence. Let the laugh rip. Leave a beat between jokes. High fidelity vocal."
]
SUNNY=("Rack 'em, Pete. I'll break. ... I call it a good start. ... "
       "How much of you is still Pete? ... And sixty percent hot air! ... "
       "You counting angles again? ... So what happens if you win? ... "
       "With two caps? Good luck with that! ... Ha! ... Nice shot. ... "
       "Good game, Pete. ... You're on.")
WESTERN=[
    "A woman from a small town in the American Southwest in her late twenties. A warm conversational midrange, a slight country twang, a clear youthful voice with a tiny bit of grit. She is a competent, relaxed pool player teasing her old buddy with dry humor. She sounds amused and confident. Natural speed. Smile with the questions and give the punchlines a little bite. Small pauses between lines. Clean studio dialogue, no music.",
    "Friendly young female speaking natural Western American English, mid pitch, bright yet grounded, soft husky edges. Act out a friendly game of pool, quick-witted and a little cocky but down-to-earth. Give each question a playful punch and each reply a huge grin. A little laugh. This is dry spoken video game dialogue. Leave some air between the lines. Absolutely no singing.",
    "Female actor, 28, everyday small town Nevada, a little low and smoky with a casual American cowboy drawl. A real conversation with a pal. She's quietly confident and teasing with real comic timing. She knows she's got him beat. She laughs at his jokes and hits back with her own. Each line stands on its own. No background sound."
]

CHET=("I run a general store. I don't generally lose. ... "
      "Hey! You nick that felt, you're buying it. ... Well, look at that. ... "
      "Always happy to do business. ... That's gonna cost me. ... Good game.")
SHOPKEEPER=[
    "A man in his middle thirties, a likeable small town American shopkeeper. Dry, slightly nasal, clear articulate natural English. A confident, easygoing tenor in a casual conversation. Teasing his friend at the pool table. A little smug. Take a breath between sentences. Clean spoken dialogue.",
    "Male speaker with a mid pitched voice, a bright friendly American western accent and a hint of a rasp. A real small town store clerk trying to look tough. Sarcastic and understated, brisk dialogue, laughs under his breath. Natural conversational inflections, easy to understand. Each line stands alone."
]
def main(args):
    DEST.mkdir(parents=True,exist_ok=True)
    model=Qwen3TTSModel.from_pretrained(str(MODEL),device_map='cuda:0',dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True)
    print('Voice ready',torch.cuda.get_device_name(),flush=True)
    for arg in args:
        *tag,i,s=arg.split('/')
        who=tag[0] if tag else 'voice'
        text,styles={'voice':(TAKE,STYLE),'sunny':(SUNNY,WESTERN),'chet':(CHET,SHOPKEEPER)}[who]
        index,seed=int(i),int(s)
        torch.manual_seed(seed)
        start=time.time()
        with torch.no_grad():
            wav,rate=model.generate_voice_design(text=text,language='English',instruct=styles[index],
                max_new_tokens=535,temperature=.83,subtalker_temperature=.81,top_p=.95)
        path=DEST/f'{who}-{index}-{seed}.wav'
        sf.write(path,wav[0],rate,subtype='PCM_16')
        print(path.name,len(wav[0])/rate,rate,'generated in',time.time()-start,flush=True)
if __name__=='__main__':main(sys.argv[1:])
