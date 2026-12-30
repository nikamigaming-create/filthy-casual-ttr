"""Read-only QA native cue pose solver and geometric legal-contact planner.
Never sends input, moves an object, or edits match state. Run --selftest.
aim --item0..23 [--hand R] points native gravity glove at any equipment.
align --axis X Y Z [--cue 0 --hand R]; reacquire diagnostics afterward.
place --tip X Y Z [--cue 0 --hand R]; repeats translate measured tip error.
plan returns a candidate, not a guaranteed pot or legal completed shot.
"""
import argparse, json, math, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DIAMETER = 24.
MAX_REACH = 135.
POCKETS = [(x,y) for y in (-10.,502.) for x in (0.,504.,1008.)]

def unit(v):
    v=np.asarray(v,dtype=float); n=np.linalg.norm(v)
    if not np.isfinite(v).all() or n<1e-10: raise ValueError("Invalid zero/nonfinite direction")
    return v/n

def rotation(ypr):
    y,p,r=np.radians(ypr);cy,sy,cp,sp,cr,sr=np.cos(y),np.sin(y),np.cos(p),np.sin(p),np.cos(r),np.sin(r)
    return np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]) @ np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]]) @ np.array([[cr,sr,0],[-sr,cr,0],[0,0,1]])

def euler(matrix):
    forward=-matrix[:,2];up=matrix[:,1]
    yaw=math.atan2(-forward[0],-forward[2]);pitch=math.asin(float(np.clip(forward[1],-1,1)))
    if abs(math.cos(pitch))<1e-7:
        raise ValueError("Euler pole: split alignment into smaller steps")
    right=unit(np.cross(forward,[0,1,0]));trueup=np.cross(right,forward)
    roll=math.atan2(float(up@right),float(up@trueup))
    return np.degrees([yaw,pitch,roll])

def shortest_arc(start,end):
    start,end=unit(start),unit(end);c=float(np.clip(start@end,-1,1));v=np.cross(start,end)
    if c>1-1e-12:return np.eye(3)
    if c<-1+1e-9:
        basis=np.eye(3)[int(np.argmin(np.abs(start)))];axis=unit(np.cross(start,basis))
        return 2*np.outer(axis,axis)-np.eye(3)
    k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
    return np.eye(3)+k+k@k/(1+c)

def limited_rotation(start,end,max_degrees):
    start,end=unit(start),unit(end);angle=math.acos(float(np.clip(start@end,-1,1)))
    if angle<1e-9:return np.eye(3),0.
    full=shortest_arc(start,end)
    if angle<=math.radians(max_degrees):return full,math.degrees(angle)
    # Axis-angle interpolation, including the exactly opposite case.
    if math.pi-angle<1e-6:
        axis=unit(np.cross(start,np.eye(3)[int(np.argmin(np.abs(start)))]))
    else:axis=unit(np.cross(start,end))
    theta=math.radians(max_degrees);k=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    return np.eye(3)+math.sin(theta)*k+(1-math.cos(theta))*(k@k),math.degrees(angle)

def held_cue(equipment,hand):
    mask=1 if hand=="L" else 2
    found=[i for i,item in enumerate(equipment["items"][:4])
           if item.get("valid") and int(item.get("held",0))&mask]
    if len(found)!=1:raise ValueError(f"Expected one native cue held by {hand}, found {found}")
    return found[0]

def cue_argument(text):
    if text=="auto":return None
    value=int(text)
    if value not in range(4):raise argparse.ArgumentTypeError("Cue must be auto or0..3")
    return value

def world_tracking_map(equipment):
    pairs=[i for i in equipment["items"] if i.get("valid") and
           np.isfinite(i.get("world",[])).all() and len(i.get("world",[]))==3 and
           len(i.get("tracking",[]))==3]
    if len(pairs)<3:raise ValueError("Need three native world/tracking pairs")
    x=np.array([i["world"]for i in pairs]);y=np.array([i["tracking"]for i in pairs])
    xm=x.mean(0);ym=y.mean(0);a=x-xm;b=y-ym
    u,sv,vt=np.linalg.svd(a.T@b)
    fix=np.diag([1.,1.,np.linalg.det(u@vt)])
    rotation_row=u@fix@vt
    scale=float(np.sum(sv*np.diag(fix))/np.sum(a*a))
    offset=ym-xm@rotation_row*scale
    error=float(np.linalg.norm(x@rotation_row*scale+offset-y,axis=1).max())
    if np.linalg.matrix_rank(a)<2 or abs(scale-1/70)>.0001 or error>.003:
        raise ValueError(f"Invalid native rigid fit: scale={scale}, maxerror={error}")
    return rotation_row,scale,offset,error

def stage(match,equipment,state,manifest,hand):
    planned=plan(match,equipment)
    if not planned.get("available"):return planned
    rr,scale,offset,error=world_tracking_map(equipment)
    yaw=math.radians(manifest["table_master_rotation_degrees"][2])
    cs,sn=math.cos(yaw),math.sin(yaw)
    table=np.array(manifest["table_master_position"])
    nx,ny=planned["nx"],planned["ny"]
    world_axis=unit([nx*cs-ny*sn,-nx*sn-ny*cs,0])
    axis=unit(world_axis@rr)
    cue_ball=next(i for i in equipment["items"] if (int(i["ref"])&0xffffff)==0x920)
    ball=np.array(cue_ball["tracking"])
    # Compare rules to actual rendered roots; a perfect world/tracking fit does
    # not make a stale rules snapshot safe to aim against.
    sync=[]
    for i,b in enumerate(match["balls"]):
        if not b[4]:continue
        item=next((v for v in equipment["items"] if (int(v["ref"])&0xffffff)==0x920+i),None)
        if not item or not item.get("valid") or item.get("held") or item.get("pull"):continue
        lx=-109.777778+b[0]/4.5;ly=55.111111-b[1]/4.5
        expected=table+[lx*cs+ly*sn,-lx*sn+ly*cs,27.566667]
        gap=float(np.linalg.norm(expected-np.array(item["world"]))*scale)
        sync.append((i,gap))
    worst=max(sync,key=lambda pair:pair[1]) if sync else (-1,float("inf"))
    cue_index=held_cue(equipment,hand)
    held=equipment["items"][cue_index];palm=np.array(equipment["palms"][0 if hand=="L"else 1])
    tip=np.array(held["tip"]);held_axis=unit(held["axis"])
    grip_behind=float((tip-palm)@held_axis)
    grip_lateral=float(np.linalg.norm(tip-palm-grip_behind*held_axis))
    rail_distance=max(0.,planned["stance_distance"]-42)*scale
    # Native player stands just outside the rail. Extra space is earned by
    # locomotion/collision, never by extending the controller beyond arm reach.
    body_distance=rail_distance+.25
    stance=ball-axis*body_distance
    head=np.array(state["head"]["pos"]);delta=stance-head;delta[1]=0
    flat_axis=unit([axis[0],0,axis[2]])
    look_yaw=math.degrees(math.atan2(-flat_axis[0],-flat_axis[2]))
    current_yaw=float(state["head"]["ypr"][0])
    heading_delta=(look_yaw-current_yaw+180)%360-180
    address=ball-axis*.12
    hand_forward=body_distance-.12-grip_behind
    return {"operation":"native_stage_to_shot","cue":cue_index,"hand":hand,
            "shot_ready":worst[1]<=.012 and len(sync)>=3,
            "rules_native_max_error_m":worst[1],"rules_native_worst_ball":worst[0],
            "axis_tracking":axis.tolist(),"cue_ball_tracking":ball.tolist(),
            "address_tip_tracking":address.tolist(),"desired_body_tracking":stance.tolist(),
            "body_horizontal_delta_tracking":delta.tolist(),
            "heading_delta_degrees":heading_delta,"look_yaw_tracking":look_yaw,
            "rail_to_ball_m":rail_distance,"body_margin_from_rail_m":.25,
            "native_grip_behind_tip_m":grip_behind,"native_grip_lateral_m":grip_lateral,
            "predicted_hand_forward_reach_m":hand_forward,
            "comfortable_hand_reach":bool(.1<=hand_forward<=.65 and grip_lateral<=.15),
            "world_to_tracking_row_rotation":rr.tolist(),"world_to_tracking_scale":scale,
            "world_to_tracking_offset":offset.tolist(),"world_tracking_fit_error_m":error,
            "table_pose_source":"Owned fixed table record via equipment manifest",
            "plan":planned,
            "sequence":["Move/turn with native locomotion toward body target; do not jump head or hand there.",
                        "Reacquire stage after every body turn: tracking axes have changed.",
                        "Require rules/native sync; align the actual held cue to returned axis.",
                        "Reacquire and translate measured tip to address with bounded place corrections.",
                        "Perform continuous physical forward stroke, keeping native grip; no node/ball writes."]}

def cue_pose(equipment,state,cue_index,hand):
    if not equipment.get("available"):raise ValueError("Native equipment diagnostics unavailable")
    item=equipment["items"][cue_index]
    if not item.get("valid") or "tip" not in item:raise ValueError("Cue has no current native pose")
    mask=1 if hand=="L" else 2
    if not int(item.get("held",0))&mask:raise ValueError(f"Cue {cue_index} is not natively held by {hand}")
    h=state["hand"+hand]
    if not h.get("valid"):raise ValueError("Simulator hand pose invalid")
    return item,h

def align(equipment,state,cue,hand,axis,max_angle):
    item,h=cue_pose(equipment,state,cue,hand)
    delta,error=limited_rotation(item["axis"],axis,max_angle)
    return {"operation":"rotate_controller_only","hand":hand,"cue":cue,"ref":item["ref"],
            "axis_error_degrees":error,"delta_rotation":delta.tolist(),
            "target_ypr":euler(delta@rotation(h["ypr"])).tolist(),"keep_position":h["pos"],
            "measured_tip":item["tip"],"palm":equipment["palms"][0 if hand=="L" else 1],
            "next":"Reacquire actual cue pose; repeat align, then place. No assumed grip pivot."}

def place(equipment,state,cue,hand,tip,max_step,gain):
    item,h=cue_pose(equipment,state,cue,hand)
    error=np.asarray(tip)-item["tip"];delta=error*gain;n=np.linalg.norm(delta)
    if n>max_step:delta*=max_step/n
    return {"operation":"translate_controller_only","hand":hand,"cue":cue,"ref":item["ref"],
            "tip_error_m":float(np.linalg.norm(error)),"position_delta":delta.tolist(),
            "target_pos":(np.asarray(h["pos"])+delta).tolist(),"keep_ypr":h["ypr"],
            "next":"Reacquire native tip and repeat; preserve the native held cue."}

def aim(equipment,state,addon,item_index,hand,max_angle,local_point=None):
    if not 0 <= item_index < len(equipment["items"]):
        raise ValueError("Equipment index absent from current diagnostics")
    item=equipment["items"][item_index]
    gloves=addon.get("gloves")
    if not isinstance(gloves,list) or len(gloves)!=2:gloves=equipment.get("gloves")
    if not isinstance(gloves,list) or len(gloves)!=2:raise ValueError("Current native glove rays unavailable")
    glove=gloves[0 if hand=="L" else 1];h=state["hand"+hand]
    if not equipment.get("available") or not item.get("valid") or not glove.get("valid") or not h.get("valid"):
        raise ValueError("Current native equipment/glove/hand unavailable")
    target_tracking=np.asarray(item["tracking"],dtype=float)
    local_world=None
    if local_point is not None:
        point=np.asarray(local_point,dtype=float)
        if point.shape!=(3,) or not np.isfinite(point).all():
            raise ValueError("Local aim point must contain three finite model units")
        native_rotation=np.asarray(item["rotation"],dtype=float).reshape(3,3)
        if not np.isfinite(native_rotation).all():raise ValueError("Invalid native root rotation")
        local_world=np.asarray(item["world"])+native_rotation@point*float(item["scale"])
        rr,scale,offset,_=world_tracking_map(equipment)
        target_tracking=local_world@rr*scale+offset
    target=unit(target_tracking-glove["origin"])
    delta,error=limited_rotation(glove["forward"],target,max_angle)
    return {"operation":"aim_gravity_glove_only","hand":hand,"item":item_index,"ref":item["ref"],
            "axis_error_degrees":error,"delta_rotation":delta.tolist(),
            "target_ypr":euler(delta@rotation(h["ypr"])).tolist(),"keep_position":h["pos"],
            "target_tracking":target_tracking.tolist(),"glove_origin":glove["origin"],
            "local_point":local_point,"point_world":local_world.tolist() if local_world is not None else None,
            "candidate":glove.get("candidate"),"next":"Reacquire glove/item and repeat; native trigger/flick remains operator-owned."}

def model_point(equipment,item_index,local_point):
    item=equipment["items"][item_index]
    if not equipment.get("available") or not item.get("valid"):
        raise ValueError("Current native item pose unavailable")
    rotation=np.asarray(item["rotation"],dtype=float).reshape(3,3)
    point=np.asarray(local_point,dtype=float)
    if not np.isfinite(rotation).all() or not np.isfinite(point).all():
        raise ValueError("Nonfinite model point or rotation")
    world=np.asarray(item["world"])+rotation@point*float(item["scale"])
    rr,scale,offset,error=world_tracking_map(equipment)
    return {"operation":"read_native_model_point","item":item_index,
            "point_world":world.tolist(),"target_tracking":(world@rr*scale+offset).tolist(),
            "world_tracking_fit_error_m":error}

def segment_distance(point,start,end):
    p,a,b=map(lambda v:np.asarray(v,dtype=float),(point,start,end));d=b-a
    if float(d@d)<1e-12:return float(np.linalg.norm(p-a))
    t=float(np.clip((p-a)@d/(d@d),0,1))
    return float(np.linalg.norm(p-a-t*d))

def path_clear(balls,start,end,exclude):
    return all(not b[4] or i in exclude or segment_distance(b[:2],start,end)>=DIAMETER+.2 for i,b in enumerate(balls))

def stance_distance(cue,axis):
    x,y=cue;nx,ny=axis;bx=-109.777778+x/4.5;by=55.111111-y/4.5
    dx,dy=-nx,ny;dist=1e6
    if abs(dx)>.0001:dist=min(dist,((115 if dx>0 else -115)-bx)/dx)
    if abs(dy)>.0001:dist=min(dist,((62 if dy>0 else -62)-by)/dy)
    return max(0.,dist)+42.

def legal_targets(balls,group):
    if group==0:return [i for i in range(1,16) if i!=8 and balls[i][4]]
    if group not in (1,2):raise ValueError("Unknown player group")
    own=range(1,8) if group==1 else range(9,16)
    remaining=[i for i in own if balls[i][4]]
    return remaining or ([8] if balls[8][4] else [])

def tracking_map(match,equipment):
    rows=[];points=[]
    for i,b in enumerate(match["balls"]):
        if not b[4]:continue
        item=next((x for x in equipment["items"] if (int(x["ref"])&0xffffff)==0x920+i),None)
        if item and item.get("valid") and not item.get("held") and not item.get("pull"):
            rows.append([b[0],b[1],1]);points.append(item["tracking"])
    if len(rows)<3:return None
    rows=np.asarray(rows);points=np.asarray(points)
    coeff,_,rank,_=np.linalg.lstsq(rows,points,rcond=None)
    error=float(np.linalg.norm(rows@coeff-points,axis=1).max())
    if rank<3 or error>.005:return None
    # One simulation unit is1/4.5 game units, nominal70game units/metre.
    scale=np.linalg.norm(coeff[:2],axis=1)
    if any(abs(scale-1/315)>.0002):return None
    return coeff,error

def plan(match,equipment=None):
    for flag in ("moving","finished","inhand","shotPending","equipmentPause"):
        if match.get(flag):return {"available":False,"reason":flag}
    if int(match.get("turn",-1))!=0:return {"available":False,"reason":"Not player's turn"}
    balls=match["balls"]
    if len(balls)!=16 or any(len(b)<5 or not np.isfinite(b[:5]).all() for b in balls):raise ValueError("Invalid balls")
    if not balls[0][4]:return {"available":False,"reason":"Cue ball inactive"}
    targets=legal_targets(balls,int(match["playerGroup"]));cue=np.asarray(balls[0][:2]);candidates=[];fallback=[]
    for index in targets:
        obj=np.asarray(balls[index][:2]);direct=obj-cue;distance=np.linalg.norm(direct)
        if distance<=DIAMETER:continue
        direction=unit(direct);contact=obj-DIAMETER*direction;reach=stance_distance(cue,direction)
        if reach<=MAX_REACH and path_clear(balls,cue,contact,{0,index}):
            fallback.append({"kind":"legal_first_contact","object":index,"pocket":None,
                "nx":float(direction[0]),"ny":float(direction[1]),"ghost":contact.tolist(),
                "stance_distance":reach,"speed":float(min(950,max(300,math.sqrt(300*distance+90000)))),
                "score":-float(distance),"warning":"Legal first contact only; a rail/pot is still required."})
        for pocket_index,pocket in enumerate(POCKETS):
            path=np.asarray(pocket)-obj;travel=float(np.linalg.norm(path))
            if travel<1:continue
            to_pocket=unit(path);ghost=obj-DIAMETER*to_pocket
            if not (12<=ghost[0]<=988 and 12<=ghost[1]<=488):continue
            aim=ghost-cue;run=float(np.linalg.norm(aim))
            if run<1:continue
            aim/=run;cut=float(aim@to_pocket);reach=stance_distance(cue,aim)
            if cut<.35 or reach>MAX_REACH:continue
            if not path_clear(balls,cue,ghost,{0,index}):continue
            # Cue ball is initially behind object, so ignore it on the second segment.
            if not path_clear(balls,obj,pocket,{0,index}):continue
            speed=math.sqrt((300*travel+14400)/(cut*cut*.9409)+300*run)
            if speed>950:continue
            candidates.append({"kind":"pot_candidate","object":index,"pocket":pocket_index,
                "pocket_xy":list(pocket),"ghost":ghost.tolist(),"nx":float(aim[0]),"ny":float(aim[1]),
                "cut_cos":cut,"stance_distance":reach,"speed":speed,
                "score":2000*cut-run-.8*travel})
    pool=candidates or fallback
    if not pool:return {"available":False,"reason":"No unobstructed reachable legal contact"}
    result=max(pool,key=lambda c:c["score"]);result=dict(result,available=True,
        legal_targets=targets,pot_candidates=len(candidates),speed_units="simulation units/second",
        nominal_physical_speed_mps=result["speed"]/315.,
        no_runtime_mutation=True)
    mapping=tracking_map(match,equipment) if equipment else None
    if mapping:
        coefficients,error=mapping;ball=np.array([*cue,1.])@coefficients
        axis=unit(result["nx"]*coefficients[0]+result["ny"]*coefficients[1])
        result.update(cue_ball_tracking=ball.tolist(),axis_tracking=axis.tolist(),
                      address_tip_tracking=(ball-axis*.12).tolist(),tracking_fit_error_m=error)
    else:result["tracking_unavailable"]="Need >=3 valid noncollinear active native ball positions"
    return result

def selftest():
    for a,b in [([1,0,0],[0,1,0]),([0,0,-1],[0,0,1]),([1,2,3],[-2,1,4])]:
        r=shortest_arc(a,b);assert np.allclose(r@unit(a),unit(b));assert np.allclose(r.T@r,np.eye(3));assert np.linalg.det(r)>.999
    for angles in [(25,30,-45),(-150,-65,82),(0,0,0)]:
        assert np.allclose(rotation(euler(rotation(angles))),rotation(angles))
    balls=[[0,0,0,0,0]for _ in range(16)];balls[0]=[100,250,0,0,1];balls[1]=[400,250,0,0,1];balls[8]=[800,300,0,0,1]
    assert legal_targets(balls,1)==[1] and legal_targets(balls,0)==[1]
    balls[1][4]=0;assert legal_targets(balls,1)==[8];balls[1][4]=1
    assert path_clear(balls,[100,100],[500,100],{0})
    balls[2]=[300,110,0,0,1];assert not path_clear(balls,[100,100],[500,100],{0})
    assert abs(stance_distance([250,250],[1,0])-102.777777)<1e-4
    balls[2][4]=0
    result=plan({"balls":balls,"turn":0,"playerGroup":1})
    assert result["available"] and result["object"]==1 and result["object"]!=8
    equipment={"available":True,"items":[{"valid":True,"ref":i,"tracking":[1,0,-1]}for i in range(24)]}
    state={"handR":{"valid":True,"pos":[0,0,0],"ypr":[0,0,0]}}
    addon={"gloves":[{}, {"valid":True,"origin":[0,0,0],"forward":[0,0,-1]}]}
    result=aim(equipment,state,addon,23,"R",180)
    fallback=aim(dict(equipment,gloves=addon["gloves"]),state,{},23,"R",180)
    assert np.allclose(result["target_ypr"],fallback["target_ypr"]) and result["candidate"]==fallback["candidate"]
    assert result["item"]==23 and result["ref"]==23
    assert np.allclose(rotation(result["target_ypr"])@np.array([0,0,-1]),unit([1,0,-1]))
    world=np.array([[0,0,0],[70,0,0],[0,70,0],[0,0,70]],dtype=float)
    expected_r=rotation([110,0,0]);expected_t=np.array([.3,1.1,-.8])
    fixture={"items":[{"valid":True,"world":x.tolist(),"tracking":y.tolist()}
             for x,y in zip(world,world@expected_r/70+expected_t)]}
    actual_r,actual_scale,actual_t,fit_error=world_tracking_map(fixture)
    assert np.allclose(actual_r,expected_r) and abs(actual_scale-1/70)<1e-8
    assert np.allclose(actual_t,expected_t) and fit_error<1e-8
    fixture["available"]=True
    fixture["items"][0].update(ref=123,rotation=np.eye(3).ravel().tolist(),scale=2.)
    result=aim(fixture,state,addon,0,"R",180,[1.,2.,3.])
    assert np.allclose(result["point_world"],[2,4,6])
    assert np.allclose(result["target_tracking"],np.array([2,4,6])@expected_r/70+expected_t)
    held_fixture={"items":[{"valid":True,"held":0},{"valid":True,"held":2}]}
    assert held_cue(held_fixture,"R")==1
    print(json.dumps({"selftest":"PASS","checks":["shortest arc including180","Euler roundtrip","segment obstruction","illegal8/open-table legality","native stance","legal planner","gravity aim item23","rotated native world/tracking fit","actual held cue1","solid model point world/tracking transform"]}))

def load(path):
    # Native diagnostic writers replace text in place; tolerate a partial frame.
    for attempt in range(5):
        try:return json.loads(path.read_text(encoding="utf-8-sig"))
        except (json.JSONDecodeError, PermissionError):
            if attempt==4:raise
            time.sleep(.025)

def freshness(paths):
    stamps=[p.stat().st_mtime for p in paths]
    if max(stamps)-min(stamps)>2 or time.time()-min(stamps)>5:
        raise ValueError("Stale or different-frame diagnostics; reacquire from the active match/session")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--session",type=Path,default=ROOT/"sim-session");p.add_argument("--selftest",action="store_true")
    sub=p.add_subparsers(dest="operation")
    for name in ("align","place","aim"):
        q=sub.add_parser(name)
        if name=="aim":q.add_argument("--item","--cue",dest="cue",type=int,choices=range(24),default=0,
                                     help="Equipment index: cues0..3, rack4, chalk5..7, balls8..23")
        else:q.add_argument("--cue",type=cue_argument,default=None,help="Actual held cue: auto(default) or0..3")
        q.add_argument("--hand",choices=("L","R"),default="R")
        if name=="aim":
            q.add_argument("--max-angle",type=float,default=30.)
            q.add_argument("--local-point",type=float,nargs=3,
                           help="Aim inside a solid model piece; rack straight edge: -11 0 0")
        elif name=="align":q.add_argument("--axis",type=float,nargs=3,required=True);q.add_argument("--max-angle",type=float,default=30.)
        else:q.add_argument("--tip",type=float,nargs=3,required=True);q.add_argument("--max-step",type=float,default=.12);q.add_argument("--gain",type=float,default=.8)
    q=sub.add_parser("point");q.add_argument("--item",type=int,choices=range(24),default=0);q.add_argument("--local-point",type=float,nargs=3,required=True)
    sub.add_parser("plan")
    q=sub.add_parser("stage");q.add_argument("--hand",choices=("L","R"),default="R")
    q.add_argument("--manifest",type=Path,default=ROOT/"work/pool-equipment/equipment-manifest.json")
    a=p.parse_args()
    if a.selftest:selftest();return
    paths=[a.session/"pool-equipment.json",a.session/"state.json"]
    if a.operation in ("plan","stage"):paths.append(a.session/"pool-match-state.json")
    if a.operation=="aim" and (a.session/"addon-state.json").exists():paths.append(a.session/"addon-state.json")
    freshness(paths)
    equipment=load(a.session/"pool-equipment.json")
    if a.operation in ("align","place") and a.cue is None:a.cue=held_cue(equipment,a.hand)
    if a.operation=="plan":result=plan(load(a.session/"pool-match-state.json"),equipment)
    elif a.operation=="stage":result=stage(load(a.session/"pool-match-state.json"),equipment,
                                          load(a.session/"state.json"),load(a.manifest),a.hand)
    elif a.operation=="point":
        result=model_point(equipment,a.item,a.local_point)
    elif a.operation=="aim":
        if not 0<a.max_angle<=180:raise ValueError("max-angle must be in(0,180]")
        result=aim(equipment,load(a.session/"state.json"),load(a.session/"addon-state.json") if (a.session/"addon-state.json").exists() else {},a.cue,a.hand,a.max_angle,a.local_point)
    elif a.operation=="align":
        if not 0<a.max_angle<=180:raise ValueError("max-angle must be in(0,180]")
        result=align(equipment,load(a.session/"state.json"),a.cue,a.hand,a.axis,a.max_angle)
    elif a.operation=="place":
        if not 0<a.max_step<=.5 or not 0<a.gain<=1:raise ValueError("Invalid bounded correction")
        result=place(equipment,load(a.session/"state.json"),a.cue,a.hand,a.tip,a.max_step,a.gain)
    else:p.error("Choose aim/align/place/plan/stage or --selftest")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
