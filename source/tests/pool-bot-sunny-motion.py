"""Private QA: retarget original Sunny timing to normal XR controller input.
No object, bone, hit, inventory or ownership writes. --play is explicit.
Authoring frame X right,Y shot-forward,Z up; tracking metres X right,Y up,
Z back. Native cue remains owned by the settled right controller grip.
"""
import argparse, ast, hashlib, json, math, time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'pool-vr/stroke_study.py'

def source_curve():
    wanted={'DURATION','ACTOR_SCALE','CONTACT','CUE_SLOPE','BALL_RADIUS','CONTACT_PULL','KEYS'}
    tree=ast.parse(SOURCE.read_text()); nodes=[]
    for n in tree.body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in wanted for t in n.targets):nodes.append(n)
        if isinstance(n,ast.FunctionDef) and n.name in ('ease','pull'):nodes.append(n)
    env={'np':np,'math':math};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SOURCE),'exec'),env)
    return env
C=source_curve()

def read(path):
    for _ in range(8):
        try:return json.loads(Path(path).read_text())
        except (OSError,ValueError):time.sleep(.01)
    raise RuntimeError('Unreadable current snapshot: '+str(path))

def bounds(pos,head,forward,hand):
    p=np.asarray(pos);h=np.asarray(head);f=np.asarray(forward)
    if not np.isfinite(p).all() or np.linalg.norm(p-h)>.90:raise ValueError(hand+' exceeds .90m head reach')
    along=float(p@f);side=float(p@np.array([-f[2],0,f[0]]))
    # Raw tracking origin stays behind a leaned HMD; forward reach must use
    # the same head-relative frame as the reach sphere for either hand.
    if along<-.05 or abs(side)>.65 or float((p-h)@f)>.90:raise ValueError(hand+' exceeds body-side bounds')

def sample(spec,t):
    axis=np.array(spec['axis']);axis/=np.linalg.norm(axis)
    right=np.array(spec['rightAddress'])+axis*(spec['addressGap']-C['ACTOR_SCALE']*C['pull'](t)/70.)
    w=C['ease'](t/1.2)*(1-C['ease']((t-5.95)/1.25))
    left=np.array(spec['leftRest'])*(1-w)+np.array(spec['leftBridge'])*w
    # Small source-like set-down arc vanishes at address; bridge stays still.
    left[1]+=.025*math.sin(math.pi*w)
    bounds(right,spec['head'],spec['forward'],'R');bounds(left,spec['head'],spec['forward'],'L')
    return {'seconds':float(t),'right':right.tolist(),'left':left.tolist(),'pullGameUnits':C['pull'](t)}

def plan(spec):
    samples=[sample(spec,t) for t in np.linspace(0,C['DURATION'],433)]
    return {'source':str(SOURCE),'sourceSHA256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'duration':C['DURATION'],'contactTime':C['CONTACT'],'spec':spec,'samples':samples}

def play(spec,session,report_path):
    result={'pid':spec['pid'],'ref':spec['ref'],'pass':False,'samples':[],'sourceSHA256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
    try:
        plan(spec) # full-path bounds before any command
        state=read(session/'state.json');seq=int(state['cmdSeq']);start=time.perf_counter();period=.05
        while True:
            now=time.perf_counter();t=min(C['DURATION'],now-start+period)
            s=read(session/'state.json');e=read(session/'pool-equipment.json')
            if s['pid']!=spec['pid'] or not s['sessionRunning']:raise RuntimeError('Session changed')
            held=[v for v in e['items'][:4] if v.get('valid') and int(v.get('held',0))&2]
            if len(held)!=1 or held[0]['ref']!=spec['ref'] or not held[0].get('publication'):raise RuntimeError('Visible native cue ownership changed')
            q=sample(spec,t);lines=[]
            for hand,key in [('l','left'),('r','right')]:
                bounds(q[key],s['head']['pos'],spec['forward'],hand.upper())
                angles=spec[key+'Ypr'];v=q[key]+angles
                lines.append('hand '+hand+' to grip '+' '.join(format(float(x),'.6f') for x in v)+' 50')
            seq=int(s['cmdSeq']);command=session/'command.txt'
            command.write_text('\n'.join(lines)+'\n')
            deadline=time.perf_counter()+.25
            while True:
                ack=read(session/'state.json')
                if ack['pid']!=spec['pid']:raise RuntimeError('Session changed during motion')
                if int(ack['cmdSeq'])>=seq+2:
                    if ack.get('lastCmdError'):raise RuntimeError(ack['lastCmdError'])
                    break
                if time.perf_counter()>deadline:raise RuntimeError('XR motion acknowledgement timeout')
                time.sleep(.005)
            result['samples'].append({'wall':time.perf_counter()-start,**q})
            if t>=C['DURATION']:break
            wait=start+t-time.perf_counter()
            if wait>0:time.sleep(wait)
        time.sleep(.08);result['pass']=True;result['wallSeconds']=time.perf_counter()-start
    except Exception as ex:result['error']=str(ex);raise
    finally:Path(report_path).write_text(json.dumps(result,indent=2))

def anatomical_frame(wrist,index,pinky):
    a=np.asarray(index)-np.asarray(wrist);b=np.asarray(pinky)-np.asarray(wrist)
    normal=np.cross(a,b);normal/=np.linalg.norm(normal)
    forward=a+b;forward-=normal*float(forward@normal);forward/=np.linalg.norm(forward)
    right=np.cross(forward,normal)
    return np.column_stack([right,forward,normal])

def native_plane(session,e=None,state=None):
    import importlib.util
    modspec=importlib.util.spec_from_file_location('cue_pose',ROOT/'tests/pool-equipment-pose.py');pose=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(pose)
    e=read(session/'pool-equipment.json') if e is None else e
    state=read(session/'state.json') if state is None else state
    f=e['fingers'][0]
    if not all(f.get(k,{}).get('valid') for k in ('indexBase','pinkyBase')) or not e['arms'][0]['valid']:raise ValueError('Native left MCP plane unavailable')
    actual=anatomical_frame(e['arms'][0]['hand']['tracking'],f['indexBase']['tracking'],f['pinkyBase']['tracking'])
    held=[v for v in e['items'][:4] if v.get('valid') and int(v.get('held',0))&2]
    if len(held)!=1:raise ValueError('Native right cue required for bridge plane')
    axis=pose.unit(held[0]['axis']);forward=pose.unit([axis[0],0,axis[2]])
    target=np.column_stack([np.cross(forward,[0,1,0]),forward,[0,1,0]])
    delta=target@actual.T;desired=delta@pose.rotation(state['handL']['ypr'])
    angle=lambda a,b:math.degrees(math.acos(float(np.clip(a@b,-1,1))))
    return {'pid':state['pid'],'handPoseQpc':e['handPoseQpc'],'actualFrame':actual.tolist(),'targetFrame':target.tolist(),'deltaRotation':delta.tolist(),'target_ypr':pose.euler(desired).tolist(),'backNormalUpDegrees':angle(actual[:,2],target[:,2]),'fingerForwardDegrees':angle(actual[:,1],target[:,1])}

def bridge(session):
    import sys, importlib.util
    sys.path.insert(0,str(ROOT/'pool-vr'))
    import stroke_study as stroke
    import author_sunny_pose as author
    modspec=importlib.util.spec_from_file_location('cue_pose',ROOT/'tests/pool-equipment-pose.py');pose=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(pose)
    equipment=read(session/'pool-equipment.json');state=read(session/'state.json')
    wrist=equipment['wrists'][0]
    if not wrist['valid'] or equipment.get('handPoseQpc',0)<=0:raise ValueError('Current native left wrist required')
    rr,scale,offset,error=pose.world_tracking_map(equipment)
    held=[v for v in equipment['items'][:4] if v.get('valid') and int(v.get('held',0))&2]
    if len(held)!=1:raise ValueError('One right native held cue required')
    axis=pose.unit(held[0]['axis']);forward=pose.unit([axis[0],0,axis[2]])
    right=pose.unit(np.cross(forward,[0,1,0]));basis=np.column_stack([right,forward,[0,1,0]])
    local=stroke.pose(1.4,110,15);sourceWrist=author.world(local,'Bip01 L Hand')
    origin=sourceWrist[:3,3];index=author.world(local,'Bip01 L Finger1')[:3,3]-origin;pinky=author.world(local,'Bip01 L Finger4')[:3,3]-origin
    sourcePalm=(origin+.35*(index+pinky)-author.unit(np.cross(index,pinky))*2)*stroke.ACTOR_SCALE
    sourceDelta=sourcePalm-np.array([15.,110.,56.54])
    # Retarget the authored inter-PALM span to the actual native rear grip.
    # A butt grip farther back needs a longer bridge, not stretched arms.
    rearWrist=author.world(local,'Bip01 R Hand')[:3,3]
    rearIndex=author.world(local,'Bip01 R Finger1')[:3,3]-rearWrist
    rearPinky=author.world(local,'Bip01 R Finger4')[:3,3]-rearWrist
    sourceRearPalm=(rearWrist+.35*(rearIndex+rearPinky)+author.unit(np.cross(rearIndex,rearPinky))*2)*stroke.ACTOR_SCALE
    ball=np.asarray(equipment['items'][8]['tracking'])
    actualRearBehind=float((ball-np.asarray(equipment['palms'][1]))@forward)
    sourceRearBehind=float((110-sourceRearPalm[1])/70.)
    extension=float(np.clip(actualRearBehind-sourceRearBehind,0.,.30))
    # Preserve the bridge channel's relative height under the sloping shaft.
    rise=-float(axis[1])/max(.01,float(np.linalg.norm(axis[[0,2]])))*extension
    targetPalm=ball+basis@sourceDelta/70.-forward*extension+np.array([0.,rise,0.])
    sourceChannelGap=(-sourceDelta[1]/70.)*stroke.CUE_SLOPE-sourceDelta[2]/70.
    actualSlope=-float(axis[1])/float(np.linalg.norm(axis[[0,2]]))
    targetPalm[1]=ball[1]+(-sourceDelta[1]/70.+extension)*actualSlope-sourceChannelGap

    nativeWrist=rr.T@np.array(wrist['world']['rotation']).reshape(3,3)
    calibration=pose.rotation(state['handL']['ypr']).T@nativeWrist
    plane=native_plane(session,equipment,state)
    desired=pose.rotation(plane['target_ypr'])
    # Sunny's torso lean is not the native player's torso. Preserve channel
    # contact by sliding the bridge ONLY along the actual shaft until the
    # desired anatomical wrist fits the measured native two-bone arm.
    chain=equipment['arms'][0]
    if not chain['valid']:raise ValueError('Current left arm chain required for bridge retarget')
    shoulder=np.asarray(chain['upperArm']['tracking']);elbow=np.asarray(chain['forearm']['tracking']);currentWrist=np.asarray(chain['hand']['tracking'])
    armLength=float(np.linalg.norm(shoulder-elbow)+np.linalg.norm(elbow-currentWrist));radius=.95*armLength
    localPalmOffset=nativeWrist.T@(np.asarray(equipment['palms'][0])-currentWrist)
    desiredWristRotation=np.asarray(plane['deltaRotation'])@nativeWrist
    targetWrist=targetPalm-desiredWristRotation@localPalmOffset
    d=targetWrist-shoulder;projection=float(d@axis);c=float(d@d)-radius*radius
    reachSlide=0.
    if c>0:
        disc=projection*projection-c
        if disc<0:raise ValueError('Actual cue line lies outside the measured left-arm reach sphere')
        low=projection-math.sqrt(disc);high=projection+math.sqrt(disc)
        if high<0:raise ValueError('Reachable bridge lies forward of the source bridge, not on rear shaft')
        reachSlide=max(0.,low)+.002
        bridgeBehind=-sourceDelta[1]/70.+extension+reachSlide*float(np.linalg.norm(axis[[0,2]]))
        if actualRearBehind-bridgeBehind<.35:raise ValueError('Reachable bridge would crowd the native rear grip')
        targetPalm-=axis*reachSlide;targetWrist-=axis*reachSlide
    reachRatio=float(np.linalg.norm(targetWrist-shoulder))/armLength
    if reachRatio>.951:raise ValueError('Retargeted bridge still exceeds measured native arm reach')
    targetWorld=(targetPalm-offset)@rr.T/scale
    surfaceSpec=importlib.util.spec_from_file_location('pool_surface',ROOT/'tests/pool-table-surface.py');surface=importlib.util.module_from_spec(surfaceSpec);surfaceSpec.loader.exec_module(surface)
    support=surface.surface_at(float(targetWorld[0]),float(targetWorld[1]))
    clearance=float(targetWorld[2]-support['z']) if support.get('valid') else None
    # Measured source palm center is0.454gu above its planted cloth surface.
    sourcePalmSkinClearance=float(sourcePalm[2]-stroke.CLOTH_HEIGHT)
    supportClear=bool(support.get('valid') and clearance>=sourcePalmSkinClearance-.05)
    totalBehind=float((ball-targetPalm)@forward)
    requiredSlope=actualSlope
    if support.get('valid') and not supportClear:
        requiredSlope=actualSlope+(sourcePalmSkinClearance-clearance)/70./max(.01,totalBehind)
    if requiredSlope>.5:raise ValueError('Required physical rail bridge inclination exceeds bounded26.6degrees')
    requiredAxis=pose.unit([forward[0],-requiredSlope,forward[2]])
    result={'pid':state['pid'],'ref':held[0]['ref'],'nativePalmPlane':plane,'target_world':targetWorld.tolist(),'supportClear':supportClear,'supportSurface':support,'palmSurfaceClearanceGameUnits':clearance,'sourcePalmSkinClearanceGameUnits':sourcePalmSkinClearance,'sourceCueChannelGapMeters':sourceChannelGap,'requiredCueAxis':requiredAxis.tolist(),'requiresCueElevation':bool(support.get('valid') and not supportClear),'target_ypr':pose.euler(desired).tolist(),'target_palm':targetPalm.tolist(),'bridgeExtensionMeters':extension,'nativeReachSlideAlongShaftMeters':reachSlide,'nativeArmLengthMeters':armLength,'targetWrist':targetWrist.tolist(),'targetWristReachRatio':reachRatio,'localPalmOffset':localPalmOffset.tolist(),'sourceRearPalmBehindMeters':sourceRearBehind,'actualRearPalmBehindMeters':actualRearBehind,'sourceAxialPalmSpanMeters':(sourcePalm[1]-sourceRearPalm[1])/70.,'retargetAxialPalmSpanMeters':actualRearBehind-(-sourceDelta[1]/70.+extension+reachSlide*float(np.linalg.norm(axis[[0,2]]))),'cueChannelRiseMeters':rise-float(axis[1])*reachSlide,'sourcePalmOffsetGameUnits':sourceDelta.tolist(),'calibration':calibration.tolist(),'worldTrackingFitError':error,'handPoseQpc':equipment['handPoseQpc']}
    return result

def head_offset(session):
    import importlib.util
    modspec=importlib.util.spec_from_file_location('cue_pose',ROOT/'tests/pool-equipment-pose.py');pose=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(pose)
    equipment=read(session/'pool-equipment.json');state=read(session/'state.json')
    if not state['head']['valid']:raise ValueError('Tracked head invalid')
    rr,scale,offset,error=pose.world_tracking_map(equipment)
    raw=np.asarray(state['head']['pos'],dtype=float).copy();raw[1]=0.
    world=raw@rr.T/scale
    return {'pid':state['pid'],'rawHeadHorizontalMeters':raw.tolist(),'worldHeadHorizontalGameUnits':world.tolist(),'worldTrackingFitErrorMeters':error}

def arm_clamp(session):
    e=read(session/'pool-equipment.json');state=read(session/'state.json')
    chain=e['arms'][1];grip=e['nativeGrips'][1]
    if not chain['valid'] or not grip['valid']:raise ValueError('Current native right arm chain/grip unavailable')
    shoulder=np.asarray(chain['upperArm']['tracking']);elbow=np.asarray(chain['forearm']['tracking']);wrist=np.asarray(chain['hand']['tracking'])
    length=float(np.linalg.norm(shoulder-elbow)+np.linalg.norm(elbow-wrist));reach=float(np.linalg.norm(shoulder-wrist))
    gap=float(np.linalg.norm(np.asarray(grip['tracking'])-np.asarray(e['palms'][1])))
    ratio=reach/max(length,1e-9)
    return {'pid':state['pid'],'handPoseQpc':e['handPoseQpc'],'arm':chain,'nativeGrip':grip,'actualPalm':e['palms'][1],'segmentLengthMeters':length,'shoulderWristMeters':reach,'reachRatio':ratio,'nativeGripToPalmMeters':gap,'clampProven':bool(length>.1 and ratio>=.975 and gap>.08)}

def native_channel(session):
    import sys,importlib.util
    sys.path.insert(0,str(ROOT/'pool-vr'))
    import stroke_study as stroke
    import author_sunny_pose as author
    modspec=importlib.util.spec_from_file_location('cue_pose',ROOT/'tests/pool-equipment-pose.py');pose=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(pose)
    e=read(session/'pool-equipment.json');state=read(session/'state.json');f=e['fingers'][0]
    if not f['thumbTip']['valid'] or not f['indexBase']['valid'] or not e['wrists'][0]['valid']:raise ValueError('Native bridge thumb/index/wrist unavailable')
    local=stroke.pose(1.4,110,15)
    R=anatomical_frame(author.world(local,'Bip01 L Hand')[:3,3],author.world(local,'Bip01 L Finger1')[:3,3],author.world(local,'Bip01 L Finger4')[:3,3])
    A=author.world(local,'Bip01 L Thumb12')[:3,3]*stroke.ACTOR_SCALE;B=author.world(local,'Bip01 L Finger1')[:3,3]*stroke.ACTOR_SCALE
    sourceTip=stroke.cue_tip(1.4,110,15,local);sourceAxis=pose.unit([0,1,-stroke.CUE_SLOPE]);project=np.eye(3)-np.outer(sourceAxis,sourceAxis)
    segment=B-A;fraction=float(np.clip(-(project@segment)@(project@(A-sourceTip))/((project@segment)@(project@segment)),0,1))
    point=A+fraction*segment;onAxis=sourceTip+sourceAxis*float((point-sourceTip)@sourceAxis);offsetLocal=R.T@(onAxis-point)/70.
    rr,scale,offset,error=pose.world_tracking_map(e)
    plane=native_plane(session,e,state);nativeR=np.asarray(plane['actualFrame'])
    na=np.asarray(f['thumbTip']['tracking']);nb=np.asarray(f['indexBase']['tracking']);channel=na+fraction*(nb-na)+nativeR@offsetLocal
    held=[v for v in e['items'][:4] if v.get('valid') and int(v.get('held',0))&2]
    if len(held)!=1 or not held[0].get('publication'):raise ValueError('Visible native right cue required')
    cue=held[0];axis=pose.unit(cue['axis']);tip=np.asarray(cue['tip']);behind=-float((channel-tip)@axis)
    nearest=tip-axis*behind;gap=float(np.linalg.norm(channel-nearest))
    if not .08<behind<1.4:raise ValueError('Native bridge channel is outside the usable cue shaft')
    desired=pose.unit(np.asarray(e['items'][8]['tracking'])-channel);angle=math.degrees(math.acos(float(np.clip(desired@axis,-1,1))))
    # Angle is diagnostic only: fitting moves empty L, never rotates this cue.
    surfaceSpec=importlib.util.spec_from_file_location('pool_surface',ROOT/'tests/pool-table-surface.py');surface=importlib.util.module_from_spec(surfaceSpec);surfaceSpec.loader.exec_module(surface)
    palmWorld=(np.asarray(e['palms'][0])-offset)@rr.T/scale
    palmSupport=surface.surface_at(float(palmWorld[0]),float(palmWorld[1]))
    supportClearance=float(palmWorld[2]-palmSupport['z']) if palmSupport.get('valid') else None
    supportPresent=bool(palmSupport.get('valid') and supportClearance>=-.1)
    # Recover measured vertical collision dead zone before upward V feedback.
    # Raw input can remain below the native table-clamped grip after approach.
    addon=read(session/'addon-state.json')
    rawExpected=np.asarray(state['handL']['pos'])+np.array([0.,float(addon['heightOffset']),0.])
    grip=e['nativeGrips'][0]
    if not grip['valid']:raise ValueError('Current native left grip required for collision dead-zone recovery')
    clampUp=max(0.,float(np.asarray(grip['tracking'])[1]-rawExpected[1]))
    chain=e['arms'][0];sh=np.asarray(chain['upperArm']['tracking']);el=np.asarray(chain['forearm']['tracking']);wr=np.asarray(chain['hand']['tracking']);armLength=float(np.linalg.norm(sh-el)+np.linalg.norm(el-wr));reachRatio=float(np.linalg.norm(wr-sh))/max(armLength,1e-9)
    return {'pid':state['pid'],'ref':cue['ref'],'handPoseQpc':e['handPoseQpc'],'nativePalmPlane':plane,'rawExpectedGripTracking':rawExpected.tolist(),'nativeGripTracking':grip['tracking'],'upwardCollisionDeadZoneMeters':clampUp,'actualPalmWorld':palmWorld.tolist(),'actualPalmSupport':palmSupport,'actualPalmSurfaceClearanceGameUnits':supportClearance,'supportSurfacePresent':supportPresent,'nativeArmReachRatio':reachRatio,'sourceThumbToIndexFraction':fraction,'sourceSkinOffsetFrame':'anatomical-palm','sourceSkinOffsetLocalMeters':offsetLocal.tolist(),'sourceSkinOffsetMeters':float(np.linalg.norm(offsetLocal)),'thumbNode':f['thumbTip']['node'],'indexNode':f['indexBase']['node'],'nativeChannelTracking':channel.tolist(),'nearestShaftTracking':nearest.tolist(),'perpendicularGapMeters':gap,'shaftBehindTipMeters':behind,'axisCorrectionDegrees':angle,'targetAxis':desired.tolist(),'actualPalm':e['palms'][0]}

def main():
    p=argparse.ArgumentParser();p.add_argument('--spec',type=Path);p.add_argument('--out',type=Path);p.add_argument('--play',action='store_true');p.add_argument('--session',type=Path,default=ROOT/'sim-session');p.add_argument('--selftest',action='store_true');p.add_argument('--bridge',action='store_true');p.add_argument('--head-offset',action='store_true');p.add_argument('--arm-clamp',action='store_true');p.add_argument('--native-channel',action='store_true');p.add_argument('--native-plane',action='store_true');a=p.parse_args()
    if a.native_plane:
        print(json.dumps(native_plane(a.session)));return
    if a.native_channel:
        print(json.dumps(native_channel(a.session)));return
    if a.arm_clamp:
        print(json.dumps(arm_clamp(a.session)));return
    if a.head_offset:
        print(json.dumps(head_offset(a.session)));return
    if a.bridge:
        print(json.dumps(bridge(a.session)));return
    if a.selftest:
        bounds([-.02952,.136758,-1.032509],[0,.35,-1.1],[.18702363,0,-.98235541],'R')
        try:bounds([0,.35,-2.1],[0,.35,-1.1],[0,0,-1],'R')
        except ValueError:pass
        else:raise AssertionError('Head reach still must reject genuinely outstretched input')
        frame=anatomical_frame([0,0,0],[.02,0,-.1],[-.02,0,-.1])
        assert np.allclose(frame[:,2],[0,1,0]) and np.allclose(frame.T@frame,np.eye(3)) and np.linalg.det(frame)>.999
        assert abs(C['pull'](4.62)-C['CONTACT_PULL'])<1e-8
        v=(C['pull'](4.6201)-C['pull'](4.6199))/.0002
        assert abs(v+42)<.1
        assert abs(C['pull'](1.4)-3.5)<1e-8 and C['pull'](4.88)==-5
        spec={'axis':[0,-.12,-.9928],'rightAddress':[.15,.4,-.32],'leftRest':[-.2,.35,-.3],'leftBridge':[-.08,.35,-1.2],'head':[0,.65,-.8],'forward':[0,0,-1],'addressGap':.12}
        result=plan(spec);assert len(result['samples'])==433
        for t in [1.2,2,3,4.62,5.5]:assert np.linalg.norm(np.array(sample(spec,t)['left'])-spec['leftBridge'])<1e-8
        sourceRear=86.92556595/70.;sourceBridge=22.94140236/70.;actualRear=1.445
        extension=float(np.clip(actualRear-sourceRear,0.,.30))
        assert 0<extension<=.30 and abs((actualRear-sourceBridge-extension)-(sourceRear-sourceBridge))<1e-10
        direction=np.array([0.,-.12,-math.sqrt(1-.12**2)]);d=np.array([.313,-.06,-.621]);radius=.95*.507
        projection=float(d@direction);disc=projection**2-(float(d@d)-radius**2);shift=projection-math.sqrt(disc)
        assert shift>0 and abs(np.linalg.norm(d-direction*shift)-radius)<1e-10
        print('PASS: Sunny timing, nonzero impact, reach bounds, palm-span retarget and anatomical shaft-slide solve');return
    if not a.spec or not a.out:p.error('--spec and --out required')
    spec=read(a.spec)
    if a.play:play(spec,a.session,a.out)
    else:a.out.write_text(json.dumps(plan(spec),indent=2))
if __name__=='__main__':main()
