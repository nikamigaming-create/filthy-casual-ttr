"""Stage a local VR override; upstream files remain a separate dependency."""
from pathlib import Path
import hashlib, re, shutil, struct, json
import equipment_scripts, nine_ball
ROOT=Path(__file__).resolve().parent.parent
UP=ROOT/'work/pool-upstream'
OUT=ROOT/'build/pool-vr/mod'
UDF=OUT/'NVSE/user_defined_functions/FilthyCasualPool'
UDF.mkdir(parents=True,exist_ok=True)
src=UP/'NVSE/user_defined_functions/Minigames/Pool'
def write(name,text):
    (UDF/name).write_text(text,encoding='utf-8')
# Generate defaults from the user's actual v4 source, without vendoring it.
original=(src/'Open.txt').read_text()
defaults=original.split('; BEGIN STATE DEFAULTS')[1].split('; END STATE DEFAULTS')[0]
needed=['Rack','Physics','DrawBalls','Audio','ShotStart','ResolveShot','PathClear',
        'FallbackOpponent','PlanCandidate','PlanBall','PlanStep','PlanFinish',
        'PlanOpponent','OpponentAvailable','ValidPosition','ClearTable','Challenge']
keys={'PlanCandidate':'planCandidateFn','PlanBall':'planBallFn','PlanStep':'planStepFn',
      'PlanFinish':'planFinishFn','ValidPosition':'valid'}
compiles=''
for n in needed:
    key=keys.get(n,n[0].lower()+n[1:])
    path=f'FilthyCasualPool/{n}.txt' if n in ('PlanCandidate','DrawBalls','ClearTable') else f'Minigames/Pool/{n}.txt'
    if n in ('PlanBall','FallbackOpponent'):
        path=f'FilthyCasualPool/{n}.txt'
    if n == 'Physics':
        path='FilthyCasualPool/MatchPhysics.txt'
    compiles+=f'    let aLP["{key}"] := CompileScript "{path}"\n'
    compiles+=f'    if eval (aLP["{key}"]) == 0\n        Print "FC Pool: {n} failed to compile"\n        return\n    endif\n'
# xNVSE's compiled script buffer is 0x4000 bytes. Keep literal-heavy state
# defaults and dependency binding out of Start, which also owns validation.
write('StateDefaults.txt','array_var aLP\nbegin function {aLP}\n'+defaults+'\n    SetFunctionValue 1\nend\n')
write('BindScripts.txt','array_var aLP\nbegin function {aLP}\n    SetFunctionValue 0\n'+compiles+'    SetFunctionValue 1\nend\n')
candidate=(src/'PlanCandidate.txt').read_text()
candidate=candidate.replace('    let fPlanCut := fPlanNX * fPlanDX + fPlanNY * fPlanDY','''    let aLP["candidateNX"] := fPlanNX
    let aLP["candidateNY"] := fPlanNY
    DispatchEvent "FC:PoolCandidate" aLP
    if eval (aLP["candidateReachable"]) == 0
        let aLP["candidateDone"] := 1
        return
    endif
    let fPlanCut := fPlanNX * fPlanDX + fPlanNY * fPlanDY''')
write('PlanCandidate.txt',candidate)
equipment_scripts.generate(UDF, src, ROOT)
nine_ball.generate(UDF,src)
for script in (ROOT/'pool-vr/snooker').glob('*.txt'):
    shutil.copyfile(script,UDF/script.name)
start='''int opponent
int rules
array_var aLP
array_var aRefs
array_var aSkips
array_var aPocketed
ref rTable
ref rBall
ref fnTick
ref fnRunning
ref rMarker
ref rPackage
ref fnDefaults
ref fnBindings
int i
begin function {opponent}
    if eval opponent < 0 || opponent > 11
        return
    endif
    let rules := Floor (opponent / 4)
    let opponent := opponent % 4
    if eval PlayerRef.AuxVarGetFlt "*_FC_PoolActive"
        return
    endif
    let rTable := StringToRef "00107D7B"
    if eval (rTable.GetParentCell) != (player.GetParentCell) || player.IsInCombat || player.GetDead || MenuMode
        return
    endif
    if eval player.IsWeaponOut && (player.GetEquippedObject 5) != (StringToRef "00004346")
        MessageEx "Pool: put your weapon away before playing."
        return
    endif
    if eval opponent == 1 && (SunnyRef.GetDead || SunnyRef.GetDisabled || SunnyRef.IsInCombat || (SunnyRef.GetParentCell) != (player.GetParentCell))
        MessageEx "Sunny is unavailable for pool."
        return
    endif
    if eval (Call (CompileScript "FilthyCasualPool/EquipmentInit.txt")) != 1
        MessageEx "Pool equipment is still settling. Try again in a moment."
        return
    endif
    let aLP := ar_Construct StringMap
    let fnDefaults := CompileScript "FilthyCasualPool/StateDefaults.txt"
    let fnBindings := CompileScript "FilthyCasualPool/BindScripts.txt"
    if eval fnDefaults == 0 || fnBindings == 0
        return
    endif
    if eval (Call fnDefaults aLP) == 0 || (Call fnBindings aLP) == 0
        return
    endif
    let fnTick := CompileScript "FilthyCasualPool/Tick.txt"
    let fnRunning := CompileScript "FilthyCasualPool/Running.txt"
    let aLP["close"] := CompileScript "FilthyCasualPool/Close.txt"
    if eval fnTick == 0 || fnRunning == 0 || (aLP["close"]) == 0
        return
    endif
    let aLP["table"] := rTable
    let aLP["yaw"] := rTable.GetAngle Z
    let aLP["mode"] := 1 + opponent
    let aLP["rules"] := rules
    if eval rules == 1
        let aLP["variantRack"] := CompileScript "FilthyCasualPool/NineRack.txt"
        let aLP["resolveShot"] := CompileScript "FilthyCasualPool/NineResolve.txt"
        if eval (aLP["variantRack"]) == 0 || (aLP["resolveShot"]) == 0
            Print "FC Pool: nine-ball scripts failed to compile"
            return
        endif
    elseif eval rules == 2
        let aLP["variantRack"] := CompileScript "FilthyCasualPool/SnookerRack.txt"
        let aLP["resolveShot"] := CompileScript "FilthyCasualPool/SnookerResolve.txt"
        let aLP["respot"] := CompileScript "FilthyCasualPool/SnookerRespot.txt"
        let aLP["legalTarget"] := CompileScript "FilthyCasualPool/SnookerLegal.txt"
        let aLP["paintBall"] := CompileScript "FilthyCasualPool/SnookerPaint.txt"
        let aLP["snookerPainted"] := ar_List 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0
        if eval (aLP["variantRack"]) == 0 || (aLP["resolveShot"]) == 0 || (aLP["respot"]) == 0 || (aLP["legalTarget"]) == 0 || (aLP["paintBall"]) == 0
            Print "FC Pool: six-red snooker scripts failed to compile"
            return
        endif
    endif
    let aLP["difficulty"] := 5
    let aLP["notice"] := ""
    let aLP["turn"] := 0
    let aLP["shotsLeft"] := 1
    let aLP["opponentRef"] := 0
    let aLP["opponentName"] := "Practice"
    if eval opponent == 2
        let aLP["opponentName"] := "Solo Trick Shots"
    elseif eval opponent == 3
        let aLP["opponentName"] := "Player 2"
    endif

    if eval opponent == 1
        let aLP["turn"] := 1
        let aLP["opponentRef"] := SunnyRef
        let aLP["opponentName"] := "Sunny Smiles"
        let aLP["actorRequired"] := 1
        let aLP["priorAIType"] := SunnyRef.GetCurrentAIPackage
        let aLP["priorPackage"] := SunnyRef.GetCurrentStablePackage
    endif
    let aLP["canStart"] := 0
    DispatchEvent "FC:PoolCheck" aLP
    if eval (aLP["canStart"]) == 0
        MessageEx "Pool: Sunny is busy with another activity."
        return
    endif
    let aLP["sunnyTick"] := CompileScript "FilthyCasualPool/SunnyTick.txt"
    let aLP["releaseSunny"] := CompileScript "FilthyCasualPool/ReleaseSunny.txt"
    let aLP["opponentAvailable"] := CompileScript "FilthyCasualPool/OpponentAvailable.txt"
    let aLP["equipmentMotion"] := CompileScript "FilthyCasualPool/EquipmentMotion.txt"
    let aLP["equipmentReturn"] := CompileScript "FilthyCasualPool/EquipmentReturn.txt"
    let aLP["equipmentValidate"] := CompileScript "FilthyCasualPool/EquipmentValidate.txt"
    if eval (aLP["equipmentMotion"]) == 0 || (aLP["equipmentReturn"]) == 0 || (aLP["equipmentValidate"]) == 0
        return
    endif
    if eval (Call (aLP["equipmentValidate"])) == 0
        MessageEx "Pool equipment is unavailable. Run the local equipment setup."
        return
    endif
    let aRefs := ar_Construct Array
REFS
    let aLP["ballRefs"] := aRefs
    let aLP["cueRef"] := GetFormFromMod "Pool Table Minigame.esp" "000AE0"
    if eval (aLP["sunnyTick"]) == 0 || (aLP["releaseSunny"]) == 0 || (aLP["opponentAvailable"]) == 0 || (aLP["cueRef"]) == 0
        return
    endif
    let i := 0
    while i < 16
        let rBall := aRefs[i]
        if eval rBall == 0
            MessageEx "Pool equipment is unavailable. Run the local equipment setup."
            return
        endif
        let i += 1
    loop
    let aSkips := ar_Construct Array
    let aPocketed := ar_Construct Array
    let i := 0
    while i < 16
        let aSkips[i] := 0
        let aPocketed[i] := 0
        let i += 1
    loop
    let aLP["equipmentSkip"] := aSkips
    let aLP["equipmentPocketed"] := aPocketed
    let aLP["equipmentPause"] := 0
    let aLP["equipmentWasPaused"] := 0
    let aLP["equipmentCanStart"] := 0
    DispatchEvent "FC:PoolEquipmentCheck" aLP
    if eval (aLP["equipmentCanStart"]) == 0
        MessageEx "Pool: put down the equipment before starting."
        return
    endif
    if eval opponent == 1
        let rPackage := GetFormFromMod "Filthy Casual Pool.esp" "000802"
        let rMarker := PlayerRef.AuxVarGetRef "_FC_PoolMarker"
        if eval rMarker == 0
            let rMarker := rTable.PlaceAtMe XMarker 1
        endif
        if eval rPackage == 0 || rMarker == 0
            return
        endif
        rMarker.MoveTo rTable 120 0 -24
        rMarker.Enable
        PlayerRef.AuxVarSetRef "_FC_PoolMarker" rMarker
        let aLP["actorMarker"] := rMarker
        let aLP["actorPackage"] := rPackage
        let aLP["actorIdle"] := GetFormFromMod "Filthy Casual Pool.esp" "000803"
        SetPackageLocationReference rPackage rMarker
        SunnyRef.AddScriptPackage rPackage
    endif
    let rBall := aLP["cueRef"]
    rBall.Disable
    rBall.MoveTo rTable
    Call (aLP["rack"]) aLP
    if eval rules > 0
        Call (aLP["variantRack"]) aLP
    endif
    Call (aLP["clearTable"]) aLP
    if eval (player.GetItemCount (StringToRef "00004346")) <= 0
        player.AddItem (StringToRef "00004346") 1 1
        player.EquipItem (StringToRef "00004346") 0 1
        player.SetWeaponOut 0
    endif
    let aLP["breakShot"] := 0
    if eval opponent == 1 || opponent == 3
        let aLP["breakShot"] := 1
    endif
    let aLP["vrEnd"] := 0
    let aLP["vrShot"] := 0
    let aLP["vrPlace"] := 0
    let aLP["vrShowCue"] := 0
    let aLP["actorFollow"] := 0
    let aLP["actorAimTime"] := 0
    let aLP["actorStarted"] := 0
    let aLP["actorAligned"] := 0
    let aLP["actorHitDone"] := 0
    let aLP["actorGapValid"] := 0
    let aLP["actorOwnIdle"] := 0
    let aLP["actorClockStall"] := 0
    let aLP["actorClockWait"] := 0
    let aLP["actorReady"] := 0
    let aLP["actorIdleResult"] := 0
    let aLP["actorIdleChosen"] := 0
    let aLP["actorSettled"] := 0
    let aLP["actorSettleTime"] := 0
    let aLP["lastTurn"] := -1
    let aLP["generation"] := (PlayerRef.AuxVarGetFlt "*_FC_PoolGeneration") + 1
    PlayerRef.AuxVarSetFlt "*_FC_PoolGeneration" (aLP["generation"])
    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 1
    MessageEx "POOL MODE: select Pool Cue from Weapons or grab a racked cue. Strike the cue ball. B leaves."
    CallWhile fnTick fnRunning 3 aLP
end
'''
start=start.replace('REFS',equipment_scripts.ball_refs())
write('Start.txt',start)
write('StoreCue.txt','ref legacy\nref cue\nint count\nint before\nbegin function {}\n    SetFunctionValue 0\n    let legacy := GetFormFromMod "Filthy Casual Pool Equipment.esp" "000800"\n    let cue := StringToRef "00004346"\n    if eval legacy == 0 || cue == 0\n        return\n    endif\n    let count := player.GetItemCount legacy\n    if eval count <= 0 || count > 1000\n        return\n    endif\n    let before := player.GetItemCount cue\n    player.AddItem cue count 1\n    if eval (player.GetItemCount cue) != before + count\n        return\n    endif\n    player.RemoveItem legacy count 1\n    if eval (player.GetItemCount legacy) > 0\n        player.RemoveItem cue (player.GetItemCount legacy) 1\n        return\n    endif\n    player.EquipItem cue 0 1\n    player.SetWeaponOut 0\n    MessageEx "Pool Cue ready in Weapons. Select it from the wheel or draw it from your back."\n    SetFunctionValue count\nend\n')
write('Running.txt','''array_var aLP
begin function {aLP}
    SetFunctionValue ((PlayerRef.AuxVarGetFlt "*_FC_PoolActive") && (aLP["generation"]) == (PlayerRef.AuxVarGetFlt "*_FC_PoolGeneration"))
end
''')
write('ResetProps.txt','ref rObject\nbegin function {}\n'+''.join(f'    let rObject := GetFormFromMod "Pool Table Minigame.esp" "{fid:06X}"\n    if eval rObject\n        rObject.Disable\n    endif\n' for fid in [0xAE0,*range(0xB20,0xB30)])+'end\n')
write('Close.txt','''array_var aLP
array_var refs
array_var skips
ref rObject
int i
begin function {aLP}
    DispatchEvent "FC:PoolClose" aLP
    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 0
    MessageEx "Pool mode ended. Normal controls restored."
    Call (CompileScript "FilthyCasualPool/ReleaseSunny.txt")
    let refs := aLP["ballRefs"]
    let skips := aLP["equipmentSkip"]
    let i := 0
    while i < 16
        let rObject := refs[i]
        if eval rObject && i >= 1 && i <= 12 && (aLP["rules"]) == 2
            Call (aLP["paintBall"]) rObject i 0
        endif
        if eval rObject && (skips[i]) == 0
            Call (aLP["equipmentMotion"]) rObject 2
        endif
        let i += 1
    loop
    let rObject := aLP["cueRef"]
    if eval rObject
        rObject.Disable
    endif
end
''')
write('Tick.txt','''array_var aLP
array_var balls
array_var cue
ref table
ref cueRef
ref rActor
ref rIdle
float dt
int steps
int valid
begin function {aLP}
    let table := aLP["table"]
    if eval (PlayerRef.GetParentCell) != (table.GetParentCell) || player.GetDead || player.IsInCombat || (player.GetDistance table) > 1200 || (aLP["vrEnd"])
        Call (aLP["close"]) aLP
        return
    endif
    if eval MenuMode
        DispatchEvent "FC:PoolSuspend" aLP
        return
    endif
    let dt := GetMinOf 0.0666667 (GetMaxOf 0 (GetSecondsPassed))
    let aLP["dt"] := dt
    let aLP["actorOwnIdle"] := 0
    if eval aLP["actorStarted"]
        let rActor := aLP["opponentRef"]
        let rIdle := aLP["actorIdle"]
        let aLP["actorOwnIdle"] := rActor.IsIdlePlayingEx rIdle
    endif
    let aLP["age"] += dt
    let aLP["frames"] += 1
    DispatchEvent "FC:PoolFrame" aLP
    ; B can arrive with a new native pickup. Close now so no stale skip mask
    ; reaches the table physics or draw writers in this final frame.
    if eval aLP["vrEnd"]
        Call (aLP["close"]) aLP
        return
    endif
    let balls := aLP["balls"]
    let cue := balls[0]
    if eval (aLP["equipmentPause"]) == 0
        let aLP["equipmentWasPaused"] := 0
    endif
    if eval aLP["equipmentPause"]
        ; Native equipment owns the table until release. Do not accumulate
        ; physics time or advance Sunny's planner/rules during this pause.
        let aLP["accum"] := 0
        if eval (aLP["equipmentWasPaused"]) == 0
            let aLP["equipmentWasPaused"] := 1
            let rActor := aLP["opponentRef"]
            let rIdle := aLP["actorIdle"]
            if eval rActor && rIdle && (rActor.IsIdlePlayingEx rIdle)
                rActor.ForceStopIdle
            endif
            let aLP["actorStarted"] := 0
            let aLP["actorReady"] := 0
            let aLP["actorFollow"] := 0
            let aLP["actorGapValid"] := 0
            let aLP["actorIdleChosen"] := 0
            let aLP["actorPositioned"] := 0
            let aLP["actorSettled"] := 0
            let aLP["actorAligned"] := 0
            let aLP["actorAimTime"] := 0
            let aLP["actorHitDone"] := 0
            let aLP["actorOwnIdle"] := 0
            let aLP["actorClockStall"] := 0
            let aLP["actorClockWait"] := 0
            let aLP["actorSettleTime"] := 0
            if eval (aLP["moving"]) == 0 && (aLP["shotPending"]) == 0
                let aLP["aiPlanned"] := 0
                let aLP["aiAttempted"] := 0
                let aLP["aiPlanning"] := 0
                let aLP["aiWait"] := 0
            endif
        endif
    elseif eval aLP["moving"]
        let aLP["accum"] += dt
        let steps := 0
        while (aLP["accum"]) >= 0.008333333 && steps < 8
            Call (aLP["physics"]) aLP 0.008333333
            let aLP["accum"] -= 0.008333333
            let steps += 1
        loop
    else
        let aLP["accum"] := 0
        if eval (aLP["mode"]) == 2
            if eval (Call (aLP["opponentAvailable"]) aLP) == 0
                Call (aLP["close"]) aLP
                return
            endif
            if eval (aLP["shotPending"]) && (aLP["actorFollow"]) <= 0
                Call (aLP["resolveShot"]) aLP
                MessageEx "Pool: %z" (aLP["notice"])
                let aLP["aiPlanned"] := 0
                let aLP["aiAttempted"] := 0
                let aLP["aiPlanning"] := 0
                let aLP["actorPositioned"] := 0
                let aLP["actorIdleChosen"] := 0
                let aLP["actorSettled"] := 0
                let aLP["actorSettleTime"] := 0
                let aLP["actorAimTime"] := 0
                let aLP["actorStarted"] := 0
                let aLP["actorAligned"] := 0
                let aLP["actorHitDone"] := 0
                let aLP["actorGapValid"] := 0
                let aLP["actorOwnIdle"] := 0
                let aLP["actorClockStall"] := 0
    let aLP["actorClockWait"] := 0
            endif
            if eval (aLP["finished"])
                if eval (aLP["settled"]) == 0
                    if eval (aLP["winner"]) == 0
                        MessageEx "Pool: you win!"
                    else
                        MessageEx "Pool: Sunny wins."
                    endif
                    let aLP["settled"] := 1
                endif
                Call (aLP["drawBalls"]) aLP
                Call (aLP["audio"]) aLP dt
                Call (aLP["close"]) aLP
                return
            elseif eval aLP["turn"]
                let aLP["aiWait"] += dt
                if eval (aLP["aiAttempted"]) == 0 && (aLP["aiWait"]) >= 0.8
                    let aLP["aiAttempted"] := 1
                    Call (aLP["planOpponent"]) aLP
                endif
                if eval aLP["aiPlanning"]
                    Call (aLP["planStepFn"]) aLP
                endif
                if eval (aLP["aiAttempted"]) && (aLP["aiPlanned"]) == 0 && (aLP["aiPlanning"]) == 0
                    Call (aLP["fallbackOpponent"]) aLP
                endif
                Call (aLP["sunnyTick"]) aLP
                if eval (aLP["aiPlanned"]) && (aLP["actorReady"]) && (aLP["actorContact"]) && (aLP["actorHitDone"]) == 0
                    Call (aLP["shotStart"]) aLP
                    let cue[4] := 1
                    let cue[2] := (aLP["nx"]) * (aLP["aiSpeed"])
                    let cue[3] := (aLP["ny"]) * (aLP["aiSpeed"])
                    let aLP["moving"] := 1
                    let aLP["shots"] += 1
                    let aLP["shotSound"] := 1
                    let aLP["aiWait"] := 0
                    let aLP["actorHitDone"] := 1
                endif
            endif
        elseif eval (aLP["mode"]) == 4 || (aLP["rules"]) > 0
            if eval (aLP["shotPending"])
                Call (aLP["resolveShot"]) aLP
                MessageEx "Pool: %z" (aLP["notice"])
            endif
            if eval (aLP["finished"])
                if eval (aLP["settled"]) == 0
                    if eval (aLP["winner"]) == 0
                        MessageEx "Pool: Player 1 wins!"
                    else
                        MessageEx "Pool: Player 2 wins!"
                    endif
                    let aLP["settled"] := 1
                endif
                Call (aLP["drawBalls"]) aLP
                Call (aLP["audio"]) aLP dt
                Call (aLP["close"]) aLP
                return
            endif
        elseif eval (cue[4]) == 0
            let aLP["inhand"] := 1
        endif
        if eval ((aLP["turn"]) == 0 || (aLP["mode"]) == 4) && (aLP["finished"]) == 0
            if eval aLP["inhand"]
                let valid := Call (aLP["valid"]) balls (aLP["vrBallX"]) (aLP["vrBallY"])
                if eval valid && (aLP["vrPlace"])
                    let cue[0] := aLP["vrBallX"]
                    let cue[1] := aLP["vrBallY"]
                    let cue[2] := 0
                    let cue[3] := 0
                    let cue[4] := 1
                    let aLP["inhand"] := 0
                endif
            elseif eval (aLP["vrShot"]) > 0
                if eval (aLP["mode"]) == 2 || (aLP["mode"]) == 4 || (aLP["rules"]) > 0
                    Call (aLP["shotStart"]) aLP
                endif
                let cue[2] := (aLP["vrNX"]) * (aLP["vrShot"])
                let cue[3] := (aLP["vrNY"]) * (aLP["vrShot"])
                let aLP["moving"] := 1
                let aLP["shots"] += 1
                let aLP["shotSound"] := 1
            endif
        endif
    endif
    let aLP["vrShot"] := 0
    let aLP["vrPlace"] := 0
    if eval (aLP["lastTurn"]) != (aLP["turn"])
        let aLP["lastTurn"] := aLP["turn"]
        if eval (aLP["rules"]) == 1
            MessageEx "Nine-ball: hit ball %.0f first." (aLP["lowest"])
        elseif eval (aLP["mode"]) == 4
            if eval aLP["turn"]
                if eval (aLP["playerGroup"]) == 1
                    MessageEx "Pool: Player 2's turn (Stripes)."
                elseif eval (aLP["playerGroup"]) == 2
                    MessageEx "Pool: Player 2's turn (Solids)."
                else
                    MessageEx "Pool: Player 2's turn. Table is open."
                endif
            else
                if eval (aLP["playerGroup"]) == 1
                    MessageEx "Pool: Player 1's turn (Solids)."
                elseif eval (aLP["playerGroup"]) == 2
                    MessageEx "Pool: Player 1's turn (Stripes)."
                else
                    MessageEx "Pool: Player 1's turn. Table is open."
                endif
            endif
        elseif eval aLP["turn"]
            MessageEx "Pool: Sunny's turn."
        else
            if eval (aLP["playerGroup"]) == 1
                MessageEx "Pool: your turn. You are solids."
            elseif eval (aLP["playerGroup"]) == 2
                MessageEx "Pool: your turn. You are stripes."
            else
                MessageEx "Pool: your turn. Table is open."
            endif
        endif
    endif
    Call (aLP["drawBalls"]) aLP
    Call (aLP["audio"]) aLP dt
    let cueRef := aLP["cueRef"]
    if eval aLP["vrShowCue"]
        if eval cueRef.GetDisabled
            cueRef.Enable
        endif
    elseif eval cueRef.GetDisabled == 0
        DispatchEvent "FC:PoolDraw" aLP
        cueRef.Disable
    endif
    DispatchEvent "FC:PoolDraw" aLP
end
''')
# Override only the desktop entry point. Its camera and input scripts are never called.
override=OUT/'NVSE/user_defined_functions/Minigames/Pool'
override.mkdir(parents=True,exist_ok=True)
(override/'Activate.txt').write_text('''ref target
ref who
begin function {target,who}
    if eval who == player && target == (StringToRef "00107D7B")
        if eval (PlayerRef.AuxVarGetFlt "*_FC_PoolActive") == 0
            MessageBoxExAlt (CompileScript "FilthyCasualPool/ChooseMode.txt") "POOL TABLE|Normal practice|Solo Trick Shots (Pool VATS)|Local 2-Player (Share Headset)|Play vs Sunny|Cancel"
        endif
    endif
end
''')
write('ChooseMode.txt','''int button
begin function {button}
    if eval (PlayerRef.AuxVarGetFlt "*_FC_PoolActive") == 0
        if eval button == 0
            PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1
        elseif eval button == 1
            PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 3
        elseif eval button == 2
            PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 4
        elseif eval button == 3
            PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 2
        endif
    endif
end
''')
write('SunnyTopic.txt','''ref topic
begin function {topic}
    PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 2
end
''')
write('Init.txt','''ref fn
ref topic
ref greeting
array_var choices
int i
int iChoicePresent
begin function {}
    Print "FC Pool init begin"
    PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 0
    PlayerRef.AuxVarSetFlt "*_FC_PoolActive" 0
    Call (CompileScript "FilthyCasualPool/ReleaseSunny.txt")
    Call (CompileScript "FilthyCasualPool/ResetProps.txt")
    let fn := CompileScript "FilthyCasualPool/SunnyTopic.txt"
    let topic := GetFormFromMod "Filthy Casual Pool.esp" "000804"
    StartQuest topic
    let topic := GetFormFromMod "Filthy Casual Pool.esp" "000800"
    if eval fn && topic
        SetOnDialogTopicEventHandler fn 0 topic
        SetOnDialogTopicEventHandler fn 1 topic
        Print "FC Pool registering greeting choice"
        let greeting := StringToRef "00104E7E"
        let choices := DialogResponseRelatedGetAll greeting 1
        let iChoicePresent := 0
        let i := 0
        while i < (ar_Size choices)
            if eval choices[i] == topic
                let iChoicePresent := 1
            endif
            let i += 1
        loop
        if eval iChoicePresent == 0
            DialogResponseAddRelatedTopic greeting topic 1 0
        endif
    endif
end
''')
write('ReleaseSunny.txt','''array_var aRelease
ref rMarker
ref rPackage
ref rIdle
begin function {}
    let rPackage := GetFormFromMod "Filthy Casual Pool.esp" "000802"
    let aRelease := ar_Construct StringMap
    let aRelease["table"] := StringToRef "00107D7B"
    let aRelease["opponentRef"] := SunnyRef
    let aRelease["actorPackage"] := rPackage
    let aRelease["stablePackage"] := SunnyRef.GetCurrentStablePackage
    let aRelease["removePackage"] := 0
    DispatchEvent "FC:PoolRelease" aRelease
    Print "FC Pool release: ownership checked"
    let rIdle := PlayerRef.AuxVarGetRef "*_FC_PoolIdle"
    if eval rIdle && (SunnyRef.IsIdlePlayingEx rIdle)
        SunnyRef.ForceStopIdle
    endif
    PlayerRef.AuxVarErase "*_FC_PoolIdle"
    if eval aRelease["removePackage"]
        SunnyRef.RemoveScriptPackage
        Print "FC Pool release: own package removed"
        SunnyRef.EvaluatePackage
    endif
    if eval rPackage
        SetPackageLocationReference rPackage (StringToRef "00107D7B")
    endif
    let rMarker := PlayerRef.AuxVarGetRef "_FC_PoolMarker"
    if eval rMarker
        rMarker.Disable
    endif
    Print "FC Pool release: complete"
end
''')
write('OpponentAvailable.txt','''array_var aLP
ref rActor
ref rTable
begin function {aLP}
    let rActor := aLP["opponentRef"]
    let rTable := aLP["table"]
    SetFunctionValue (rActor && rActor.GetDead == 0 && rActor.GetDisabled == 0 && rActor.IsInCombat == 0 && (rActor.GetParentCell) == (rTable.GetParentCell))
end
''')
write('SunnyTick.txt','''array_var aLP
ref rActor
ref rMarker
ref rIdle
ref rTravel
ref rActive
float gap
begin function {aLP}
    if eval aLP["actorRetryRequested"]
        let aLP["actorRetryRequested"] := 0
        let rActor := aLP["opponentRef"]
        let rIdle := aLP["actorIdle"]
        if eval rActor && rIdle && (rActor.IsIdlePlayingEx rIdle)
            rActor.ForceStopIdle
        endif
        let aLP["actorMisses"] += 1
        let aLP["actorApproachExtra"] := 10 * (aLP["actorMisses"])
        let aLP["actorStarted"] := 0
        let aLP["actorFollow"] := 0
        let aLP["actorIdleChosen"] := 0
        let aLP["actorPositioned"] := 0
        let aLP["actorSettled"] := 0
        let aLP["actorAligned"] := 0
        let aLP["actorAimTime"] := 0
        let aLP["actorOwnIdle"] := 0
        let aLP["actorSettleTime"] := 0
        return
    endif
    if eval aLP["actorStarted"]
        return
    endif
    let rActor := aLP["opponentRef"]
    let rMarker := aLP["actorMarker"]
    if eval (aLP["aiWait"]) > 45
        MessageEx "Pool: Sunny cannot reach this shot. Game ended."
        let aLP["vrEnd"] := 1
        return
    endif
    if eval (aLP["aiPlanned"]) == 0 || rActor == 0 || rMarker == 0
        return
    endif
    if eval aLP["actorMove"]
        rMarker.SetPosEx (aLP["actorX"]) (aLP["actorY"]) (aLP["actorZ"])
        rActor.EvaluatePackage
        let aLP["actorMove"] := 0
        let aLP["nearMarkerTime"] := 0
        let aLP["routeGap"] := rActor.GetDistance rMarker
        let aLP["routeStall"] := 0
    endif
    ; A blocked rail can leave the travel package standing still. Ask
    ; the native pathfinder for another point along the same shot line.
    ; Do not move the actor or replace a quest, combat or dialogue package.
    let gap := rActor.GetDistance rMarker
    if eval gap >= 29 && (aLP["actorSettled"]) == 0
        if eval gap < (aLP["routeGap"]) - 4
            let aLP["routeGap"] := gap
            let aLP["routeStall"] := 0
        else
            let aLP["routeStall"] += aLP["dt"]
        endif
        if eval (aLP["routeStall"]) > 3
            let aLP["routeStall"] := 0
            let rTravel := aLP["actorPackage"]
            let rActive := rActor.GetCurrentStablePackage
            if eval rTravel && rActive == rTravel && (rActor.IsInCombat == 0) && (rActor.GetDialogueTarget == 0)
                let aLP["actorApproachExtra"] += 5
                if eval (aLP["actorApproachExtra"]) > 20
                    let aLP["actorApproachExtra"] := 0
                endif
                let aLP["actorPositioned"] := 0
                return
            endif
        endif
    endif
    ; Travel may stop at the edge of the package radius. Allow the native
    ; pose solver to evaluate those feet after a short dwell. It still
    ; checks reach, side, height and cue contact before a shot can count.
    if eval gap < 29
        let aLP["nearMarkerTime"] += aLP["dt"]
    else
        let aLP["nearMarkerTime"] := 0
    endif
    if eval gap < 24 || (aLP["nearMarkerTime"]) >= 0.45 || (aLP["actorSettled"])
        if eval (aLP["actorSettled"]) == 0
            rMarker.MoveTo rActor
            rActor.EvaluatePackage
            let aLP["actorSettled"] := 1
        endif
        if eval (aLP["actorIdleChosen"]) == 0
            return
        endif
        if eval (aLP["actorAligned"]) == 0
            ; <=3.54 units of XY correction at the already reached approach,
            ; before planting feet. Preserve the native floor height.
            ; Keep the package destination on the same mark. MoveTo can
            ; sample the previous frame while the actor is still settling.
            rMarker.SetPosEx (aLP["actorAlignX"]) (aLP["actorAlignY"]) (rActor.GetPos Z)
            rActor.SetPosEx (aLP["actorAlignX"]) (aLP["actorAlignY"]) (rActor.GetPos Z)
            let aLP["actorAligned"] := 1
            let aLP["actorSettleTime"] := 0
            return
        endif
        let aLP["actorSettleTime"] += aLP["dt"]
        if eval (aLP["actorSettleTime"]) < 0.35
            return
        endif
        if eval (aLP["actorAlignmentOK"]) == 0
            ; If collision pushes the feet off the chosen grid, move back
            ; one stance increment along the shot before solving again.
            let aLP["alignFails"] += 1
            if eval (aLP["alignFails"]) >= 2
                let aLP["alignFails"] := 0
                let aLP["actorSettled"] := 0
                let aLP["actorPositioned"] := 0
                let aLP["actorApproachExtra"] += 5
            endif
            ; Recompute from the actual feet before playing the idle. The
            ; existing 45-second approach limit still bounds recovery.
            let aLP["actorAligned"] := 0
            let aLP["actorIdleChosen"] := 0
            let aLP["actorSettleTime"] := 0
            rActor.EvaluatePackage
            return
        endif
        rActor.SetAngle Z (aLP["actorYaw"])
        let rIdle := aLP["actorIdle"]
        PlayerRef.AuxVarSetRef "*_FC_PoolIdle" rIdle
        let aLP["alignFails"] := 0
        let aLP["actorApproachExtra"] := 0
        let aLP["actorIdleResult"] := rActor.ForcePlayIdle rIdle
        let aLP["actorStarted"] := 1
        let aLP["actorAimTime"] := 0
        let aLP["actorClockStall"] := 0
    let aLP["actorClockWait"] := 0
    endif
end
''')
# New records only: an additional top-level Sunny dialogue topic associated with
# the existing running Goodsprings dialogue quest. No vanilla record override.
def sub(t,b):return t.encode()+struct.pack('<H',len(b))+b
def z(s):return s.encode('cp1252')+b'\0'
def rec(t,id,b,flags=0):return struct.pack('<4sIIIIHH',t.encode(),len(b),flags,id,0,15,0)+b
def group(label,typ,b):return struct.pack('<4sI4siHHHH',b'GRUP',len(b)+24,label,typ,0,0,0,0)+b
def cond(fn,param):return struct.pack('<B3sfH2sIIII',0,b'\0'*3,1.,fn,b'\0'*2,param,0,0,0)
topic=0x01000800;info=0x01000801;quest=0x01000804
bank=json.loads((ROOT/'build/pool-vr/pose-bank.json').read_text())
header=sub('HEDR',struct.pack('<fII',1.34,5+len(bank),0x900+len(bank)))+sub('CNAM',z('Nikami'))+sub('MAST',z('FalloutNV.esm'))+sub('DATA',bytes(8))
tb=sub('EDID',z('FCPoolSunnyChallenge'))+sub('QSTI',struct.pack('<I',quest))+sub('FULL',z('Care for a game of pool?'))+sub('PNAM',struct.pack('<f',55))+sub('DATA',bytes([0,2]))
ib=sub('DATA',bytes([0,0,1,0]))+sub('QSTI',struct.pack('<I',quest))+sub('TPIC',struct.pack('<I',topic))+sub('PNAM',bytes(4))+sub('TRDT',struct.pack('<III B3sI B3s',0,50,0,1,bytes(3),0,1,bytes(3)))+sub('NAM1',z("Sure. Let's play."))+sub('NAM2',b'\0')+sub('NAM3',b'\0')+sub('CTDA',cond(72,0x104E84))+sub('CTDA',cond(67,0x106185))+sub('TCLF',struct.pack('<I',0xC8))+sub('SCHR',bytes.fromhex('0000000000000000000000000000000000000100'))+sub('NEXT',b'')+sub('SCHR',bytes.fromhex('0000000000000000000000000000000000000100'))
# Own travel package. Native record layout checked against GSSunny travel
# packages in the user's master. No scripts, conditions or quest edits copied.
pb=sub('EDID',z('FCPoolSunnyTravel'))+sub('PKDT',struct.pack('<IB3sI',0x00208202,6,bytes(3),0))+sub('PLDT',struct.pack('<III',0,0,0))+sub('PSDT',bytes.fromhex('ffff00ff00000000'))
for event in ('POBA','POEA','POCA'):
    pb+=sub(event,b'')+sub('INAM',bytes(4))+sub('SCHR',bytes.fromhex('0000000000000000000000000000000000000100'))+sub('TNAM',bytes(4))
idle=sub('EDID',z('FCPoolSunnyStroke'))+sub('MODL',z('Characters\\_Male\\IdleAnims\\FilthyCasualPool\\SpecialIdle_FCPool_D110_X5.kf'))+sub('ANAM',bytes(8))+sub('DATA',bytes([0x47])+bytes(7))
idle_records=rec('IDLE',0x01000803,idle)
for pose in bank:
    body=sub('EDID',z('FCPoolStroke'+str(pose['form'])))+sub('MODL',z(pose['path']))+sub('ANAM',bytes(8))+sub('DATA',bytes([0x47])+bytes(7))
    idle_records+=rec('IDLE',0x01000000+pose['form'],body)
quest_record=rec('QUST',quest,sub('EDID',z('FCPoolDialogueQuest'))+sub('FULL',z('Filthy Casual Pool'))+sub('DATA',struct.pack('<BB2sf',1,55,bytes(2),0.)))
# Quest must be registered before its topic info associations are loaded.
(OUT/'Filthy Casual Pool.esp').write_bytes(rec('TES4',0,header)+group(b'QUST',0,quest_record)+group(b'IDLE',0,idle_records)+group(b'PACK',0,rec('PACK',0x01000802,pb))+group(b'DIAL',0,rec('DIAL',topic,tb)+group(struct.pack('<I',topic),7,rec('INFO',info,ib))))

print('Staged VR scripts and Sunny dialogue:',OUT)
