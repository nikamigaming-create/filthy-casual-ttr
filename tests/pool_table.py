"""The pool table as numbers, and which shot a decent player would take. No game needed.

The match counts in its own units: 1000 x 500 across the cloth, y down the short side.
The table model is centred on itself and 4.5 match units make one of its units.
"""
import math
from dataclasses import dataclass

MATCH_PER_TABLE_UNIT=4.5
CLOTH_CENTRE=(494,248)      # The model's own origin, in match units.
BALL_WIDTH=24.6
POCKETS=((0,-10),(504,-10),(1008,-10),(0,502),(504,502),(1008,502))
SIDE_POCKET_X=504
HALF_TABLE=(115,62)         # Half the table with its wood, in table units.
HALF_CLOTH=(111,55)
HALF_HAND=6
EIGHT=8
NINE_BALL_RULES=1
SNOOKER_RULES=2
ANY_RED,ANY_COLOUR=1,2      # What the match calls the ball on. Otherwise it is one ball's number.
REDS,COLOURS=range(1,7),range(7,13)

THINNEST_CUT=.62            # Cosine of the cut angle. Thinner than this and most people miss.
CLIP=.55*BALL_WIDTH        # How far off centre a clip is aimed.
SIDE_POCKET_OPENING=.55     # How squarely a ball has to come at a side pocket.


@dataclass(frozen=True)
class Shot:
    ball: int
    pocket: tuple | None    # None: no pot is on, just hit a legal ball.
    arrive: tuple           # Where the white has to be when it meets the ball.


def to_table(point):
    """Match units to the table model's own units."""
    return (point[0]-CLOTH_CENTRE[0])/MATCH_PER_TABLE_UNIT,(CLOTH_CENTRE[1]-point[1])/MATCH_PER_TABLE_UNIT


def direction(start,end):
    """Unit vector along the cloth, in table axes."""
    (ax,ay),(bx,by)=to_table(start),to_table(end)
    length=math.dist((ax,ay),(bx,by))
    return (bx-ax)/length,(by-ay)/length


def distance_to_edge(point,heading):
    """How far it is from a point to the table's outer edge, in table units."""
    return min((half-math.copysign(1,h)*p)/abs(h) for p,h,half in zip(to_table(point),heading,HALF_TABLE) if abs(h)>1e-5)


def standing_offset(white,course,behind=68,margin=10,eye_back=52.5,eye_left=2.8):
    """Stand back along the shot or walk to a closer side rail.

    Both feet and desired eyes are in table space. The body stays outside
    the wood. Never enlarge a tracked arm to make a long reach succeed.
    """
    start=to_table(white)
    tangent=(-course[1],course[0])
    origin=[p+s*eye_left for p,s in zip(start,tangent)]
    eyes=[p-f*eye_back for p,f in zip(origin,course)]
    limits=[n+margin for n in HALF_TABLE]
    run=max(behind,distance_to_edge(white,[-n for n in course])+margin)
    feet=[p-f*run for p,f in zip(origin,course)]
    if math.dist(feet,eyes)>49 or not any(abs(v)>=lim for v,lim in zip(feet,limits)):
        # Slide the stance to the rail closest to where the eyes must be.
        near=min(range(2),key=lambda i:limits[i]-abs(eyes[i]))
        feet=eyes[:]
        feet[near]=math.copysign(max(limits[near],abs(eyes[near])),eyes[near])
    return tuple(a-b for a,b in zip(feet,start))


def hand_fits(point,heading,distance):
    """Is there room for a hand this far along from a point? On the cloth or clear of the table, not in the rail."""
    at=[abs(p+h*distance) for p,h in zip(to_table(point),heading)]
    on_cloth=all(a<cloth-HALF_HAND for a,cloth in zip(at,HALF_CLOTH))
    clear=any(a>wood+HALF_HAND for a,wood in zip(at,HALF_TABLE))
    return on_cloth or clear


def legal_balls(match):
    balls=match['balls']
    if match['rules']==NINE_BALL_RULES:return [match['lowest']]
    if match['rules']==SNOOKER_RULES:
        ball_on={ANY_RED:REDS,ANY_COLOUR:COLOURS}.get(match['ballOn'],[match['ballOn']])
        return [n for n in ball_on if balls[n][4]]
    group=match.get('playerGroup')      # 0 open table, 1 solids, 2 stripes
    ours=[n for n,ball in enumerate(balls) if n not in (0,EIGHT) and ball[4] and (not group or (n<EIGHT)==(group==1))]
    return ours or [EIGHT]


def path_is_clear(match,start,end,ignore):
    """Can a ball roll from start to end without touching another one?"""
    length=math.dist(start,end)
    if length<1:return True
    ux,uy=(end[0]-start[0])/length,(end[1]-start[1])/length
    for n,(x,y,_,_,live) in enumerate(match['balls']):
        if not n or n==ignore or not live:continue
        dx,dy=x-start[0],y-start[1]
        along,beside=dx*ux+dy*uy,abs(dx*uy-dy*ux)
        if 0<along<length+BALL_WIDTH/2 and beside<BALL_WIDTH:return False
    return True


def pot(match,ball,pocket):
    """(ease, shot) for this ball into this pocket, or None when it is not on."""
    white,at=match['balls'][0][:2],match['balls'][ball][:2]
    to_pocket=math.dist(at,pocket)
    if to_pocket<1:return None
    back=((at[0]-pocket[0])/to_pocket,(at[1]-pocket[1])/to_pocket)
    arrive=(at[0]+back[0]*BALL_WIDTH,at[1]+back[1]*BALL_WIDTH)
    run=math.dist(white,arrive)
    if run<BALL_WIDTH or not (BALL_WIDTH/2<arrive[0]<1000-BALL_WIDTH/2 and BALL_WIDTH/2<arrive[1]<500-BALL_WIDTH/2):return None
    cut=((white[0]-arrive[0])*back[0]+(white[1]-arrive[1])*back[1])/run
    if cut<THINNEST_CUT:return None
    if pocket[0]==SIDE_POCKET_X and abs(back[1])<SIDE_POCKET_OPENING:return None
    if not (path_is_clear(match,at,pocket,ball) and path_is_clear(match,white,arrive,ball)):return None
    return cut*cut/((150+to_pocket)*(200+run)),Shot(ball,pocket,arrive)


def clips(white,ball,at):
    """The two shots that only catch one side of a ball, for when a straight one cannot be reached."""
    run=math.dist(white,at)
    across=((white[1]-at[1])/run*CLIP,(at[0]-white[0])/run*CLIP)
    return [Shot(ball,None,(at[0]+side*across[0],at[1]+side*across[1])) for side in (1,-1)]


def kicks(match):
    """One-cushion escapes for a player blocked by a rail or another ball.

    Aim the white at a reflection of the target in the line touched by
    its centre at the cushion. Never count a predicted path as contact.
    """
    white=match['balls'][0][:2]
    choices=[]
    for ball in legal_balls(match):
        target=match['balls'][ball][:2]
        for axis,extent in enumerate((1000.,500.)):
            for rail in (BALL_WIDTH*.5,extent-BALL_WIDTH*.5):
                a,b=abs(rail-white[axis]),abs(rail-target[axis])
                if min(a,b)<1:continue
                point=list(white)
                point[axis]=rail
                point[1-axis]+=(target[1-axis]-white[1-axis])*a/(a+b)
                if min(math.dist(point,p) for p in POCKETS)<2*BALL_WIDTH:continue
                if not path_is_clear(match,white,point,None) or not path_is_clear(match,point,target,ball):continue
                run=math.dist(white,point)
                if run<.5*BALL_WIDTH or a/run<.25:continue
                choices.append((run+math.dist(point,target),Shot(ball,None,tuple(point))))
    return [shot for distance,shot in sorted(choices,key=lambda x:x[0])]


def choose_shots(match):
    """Every shot worth trying, best first: pots, then full hits on whatever else is in plain sight, then clips of them."""
    white=match['balls'][0][:2]
    mine=legal_balls(match)
    pots=[found for ball in mine for pocket in POCKETS if (found:=pot(match,ball,pocket))]
    pots.sort(key=lambda found:-found[0])
    place={ball:tuple(match['balls'][ball][:2]) for ball in mine}
    nearest=sorted(mine,key=lambda ball:math.dist(white,place[ball]))
    in_sight=[ball for ball in nearest if path_is_clear(match,white,place[ball],ball)]
    full=[Shot(ball,None,place[ball]) for ball in in_sight or nearest[:1]]
    return [shot for _,shot in pots]+full+[clip for shot in full for clip in clips(white,shot.ball,shot.arrive)]


def _check():
    def rack(white,**balls):
        table=[[0,0,0,0,0] for _ in range(16)]
        table[0]=[*white,0,0,1]
        for name,at in balls.items():table[int(name[1:])]=[*at,0,0,1]
        return {'balls':table,'rules':0,'playerGroup':1,'lowest':1}
    straight=rack((500,250),b1=(750,375))
    best=choose_shots(straight)[0]
    assert (best.ball,best.pocket)==(1,(1008,502)),best
    blocked=rack((500,250),b1=(750,375),b9=(875,438))
    assert (1008,502) not in [shot.pocket for shot in choose_shots(blocked)]
    hits=[shot.ball for shot in choose_shots(rack((500,250),b1=(600,250),b2=(700,250),b3=(500,400))) if not shot.pocket]
    assert hits==[1,3,1,1,3,3],'the two hides behind the one, and clips come last'
    assert [shot.arrive for shot in clips((500,250),1,(600,250))]==[(600,250+CLIP),(600,250-CLIP)],'one on each side'
    assert legal_balls(rack((500,250),b9=(100,100),b8=(200,200)))==[EIGHT],'the eight comes last'
    snooker={**rack((500,250),b1=(100,100),b8=(200,200),b9=(300,300)),'rules':SNOOKER_RULES}
    assert [legal_balls({**snooker,'ballOn':on}) for on in (ANY_RED,ANY_COLOUR,9)]==[[1],[8,9],[9]],'red, colour, one colour'
    rail={**rack((722.618,31.4665),b2=(872.246,225.55)),'rules':NINE_BALL_RULES,'lowest':2}
    trial=kicks(rail)
    assert trial and trial[0].ball==2 and trial[0].arrive[1]==BALL_WIDTH/2
    bounce=trial[0].arrive
    left=direction(rail['balls'][0][:2],bounce)
    right=direction(bounce,rail['balls'][2][:2])
    assert math.dist(left,(right[0],-right[1]))<1e-8
    blocked={**rack((722.618,31.4665),b2=(872.246,225.55),b9=(810,118)),'rules':NINE_BALL_RULES,'lowest':2}
    assert trial[0] not in kicks(blocked)
    assert abs(distance_to_edge(CLOTH_CENTRE,(1,0))-HALF_TABLE[0])<.01
    for start in ((600.608,409.005),CLOTH_CENTRE,(20,20),(980,480),(250,250)):
        for angle in range(360):
            u,v=math.cos(math.radians(angle)),math.sin(math.radians(angle))
            x,y=standing_offset(start,(u,v))
            ax,ay=to_table(start)
            assert abs(ax+x)>=125-1e-6 or abs(ay+y)>=72-1e-6
            assert math.hypot(x+52.5*u+2.8*v,y+52.5*v-2.8*u)<=72.0001
    fits=[hand_fits(CLOTH_CENTRE,(0,1),d) for d in (30,58,75)]
    assert fits==[True,False,True],'on the cloth, in the rail, in front of the table'
    print('PASS pool table: best pot, blocked pot, hidden ball, eight last, snooker, edge distance, room for a hand')


if __name__=='__main__':_check()
