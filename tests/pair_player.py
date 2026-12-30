"""Bring the regular Tour XR player to either seat. No remote state writes."""
import math
import os
from pathlib import Path
import time

import numpy as np
import pool_scenes as table
from native_truck import expr
from tour_cases import rail_player


def pocket_lines(match):
    """An intentional foul for a private QA rack. Aim the real cue, leave every ball to physics."""
    from pool_table import POCKETS,path_is_clear,Shot
    start=match['balls'][0][:2]
    def quality(p):
        distance=math.dist(start,p)
        return abs(start[1]-p[1])/distance-.00065*distance
    pockets=[p for p in POCKETS if 90<math.dist(start,p) and path_is_clear(match,start,p,0)]
    return [Shot(0,p,p) for p in sorted(pockets,key=quality,reverse=True)]


def line_up(client,match,state,core,xr,log):
    class Seat:
        session=client.dir
        root=Path(__file__).resolve().parents[1]
        def state(self,file='state.json'):return state(file)
        def core(self):return core()
        def expr(self,s):return expr(client,s)
        def xr(self,*lines):xr(*lines)
        def go(self,*lines):
            # The regular Tour fixture takes a standing position at the rail.
            if not all(s.startswith(('player.SetPosEx ','player.SetAngle Z ')) for s in lines):
                raise RuntimeError('Unsupported fixture step')
            client.send('\n'.join(lines))
        def pose(self,*lines,delay=0):
            self.xr(*lines)
            time.sleep(delay)
    player=rail_player(Seat(),table)
    from pair_sites import selected
    if match['linkSite']!=selected():raise RuntimeError('Unexpected table')
    player.white_ref=0x920 if match['linkSite']==1 else 0x940
    if player.assisted():raise RuntimeError('Paired run needs the physical stroke')
    foul=os.getenv('FC_QA_PAIR_SCRATCH')=='1' and match['shots']==1
    if foul:
        if os.getenv('FC_QA_PAIR_131')!='pool' or os.getenv('FC_QA_PAIR_SHOTS')!='3':
            raise RuntimeError('Only the dedicated private placement trial')
        plans=pocket_lines(match)
        if not plans:raise RuntimeError('No clear pocket for a scratch')
    else:plans=table.pool_table.choose_shots(match)
    if not match['shots']:
        # Break into the nearest ball. Do not predict or force a change of turn.
        plans.sort(key=lambda s:math.dist(s.arrive,match['balls'][0][:2]))
    failures=[]
    for attempt,shot in enumerate(plans[:3]):
        current=client.rack()
        if (current.get('linkCanAct')!=1 or current.get('linkSeat')!=client.seat or
            current.get('linkSerial')!=match['linkSerial'] or current.get('shots')!=match['shots']):
            raise RuntimeError('Lost the shooter turn')
        try:
            player.address(match,shot)
            player.lock(match)
            from shot_sight import frame
            cue=frame(player,client.seat,log)
            delta=player.white()[1]-cue.tip
            gap=float(delta@cue.axis)
            miss=float(np.linalg.norm(delta-cue.axis*gap))
            log('addressed',client.seat,round(gap,4),round(miss,4),attempt+1)
            if not (.045<=gap<=.245 and miss<=.041 and player.guide().get('visible')):
                raise table.CannotReach('No visible straight line on the white')
        except table.CannotReach as err:
            # Keep only a categorized reason, never command or session text.
            reasons=('guide','lock','swing','aim','bridge','grip','reach','eye','white','hand')
            failures.append(next((k for k in reasons if k in str(err).lower()),'other'))
            log('missed address',client.seat,failures[-1])
            player.relax()
            continue
        if foul:log('scratch attempt',client.seat,shot.pocket)
        def strike():
            # Keep a stable bridge and use the regular physical practice
            # strokes and forward swing. The game determines contact.
            player.practice_strokes(False)
            player.stroke(match)
        return strike
    raise RuntimeError(('Cannot reach a playable line',failures))
