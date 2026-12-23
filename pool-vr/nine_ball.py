"""Adapt the installed table physics and opponent planning for the optional rack rules."""
from pathlib import Path
from snooker_assets import snooker_surfaces


def generate(output: Path, source: Path):
    mode = '(aLP["mode"]) == 2'
    physics = (source / "Physics.txt").read_text()
    entry = 'begin function {aLP, fDt}'
    if physics.count(mode) != 8 or physics.count(entry) != 1:
        raise ValueError("The installed physics script has different shot accounting")
    physics = physics.replace(mode, 'iTrackShot').replace(entry,
        'int iTrackShot\n' + entry +
        '\n    let iTrackShot := ((aLP["mode"]) == 2 || (aLP["mode"]) == 4 || (aLP["rules"]) > 0)')
    # Snap pocket-mouth exits cleanly to their nearest pocket (0..5) instead of leaking OOB (6).
    oob_anchor = '            if eval (aA[0]) < -20 || (aA[0]) > 1020 || (aA[1]) < -30 || (aA[1]) > 530\n                let iPotted := 1\n            endif'
    if oob_anchor in physics:
        physics = physics.replace(oob_anchor,
            '            if eval iPotted == 0 && ((aA[0]) < 0 || (aA[0]) > 1000 || (aA[1]) < 0 || (aA[1]) > 500)\n'
            '                let iPotted := 1\n'
            '                let iActualPocket := 0\n'
            '                if eval (aA[0]) > 750\n'
            '                    let iActualPocket := 2\n'
            '                elseif eval (aA[0]) > 250\n'
            '                    let iActualPocket := 1\n'
            '                endif\n'
            '                if eval (aA[1]) > 250\n'
            '                    let iActualPocket += 3\n'
            '                endif\n'
            '            endif')
    (output / "MatchPhysics.txt").write_text(physics, encoding="utf-8")

    for name, start, stop, override in (
        ("PlanBall", '    if eval iPlanGroup == 0', '    let rPlanCandidate :=',
         '        if eval iPlanBall != (aLP["lowest"])\n            return\n        endif'),
        ("FallbackOpponent", '        if eval (iFallbackGroup == 0', '        if eval (aBall[4]) && iFallbackLegal',
         '            let iFallbackLegal := iFallbackBall == (aLP["lowest"])'),
    ):
        original = (source / (name + ".txt")).read_text()
        if original.count(start) != 1 or original.count(stop) != 1:
            raise ValueError("Unsupported planning script: " + name)
        lo, hi = original.index(start), original.index(stop)
        indent = start[:len(start)-len(start.lstrip())]
        snooker = ('        if eval (Call (aLP["legalTarget"]) aLP iPlanBall) == 0\n            return\n        endif'
                   if name=="PlanBall" else '            let iFallbackLegal := Call (aLP["legalTarget"]) aLP iFallbackBall')
        branch = (indent + 'if eval (aLP["rules"]) == 1\n' + override + '\n' +
                  indent + 'elseif eval (aLP["rules"]) == 2\n'+snooker+'\n'+
                  indent + 'else\n' + original[lo:hi] + indent + 'endif\n')
        (output / (name + ".txt")).write_text(original[:lo]+branch+original[hi:],encoding="utf-8")

    (output / "NineRack.txt").write_text(RACK,encoding="utf-8")
    (output / "NineResolve.txt").write_text(RESOLVE,encoding="utf-8")
    snooker_surfaces(output)


RACK = '''array_var match
array_var balls
array_var ball
array_var order
int index
int row
int col
int width
int number
begin function {match}
    let balls := match["balls"]
    let order := ar_List 1 2 3 4 9 5 6 7 8
    let index := 10
    while index < 16
        let ball := balls[index]
        let ball[4] := 0
        let index += 1
    loop
    let index := 0
    while row < 5
        let width := 1 + row
        if eval row > 2
            let width := 5 - row
        endif
        let col := 0
        while col < width
            let number := order[index]
            let ball := balls[number]
            let ball[0] := 750 + (row - 2) * 21.304
            let ball[1] := 250 + (col - (width - 1) * 0.5) * 24.6
            let index += 1
            let col += 1
        loop
        let row += 1
    loop
    let match["lowest"] := 1
end
'''

RESOLVE = '''array_var match
array_var balls
array_var ball
array_var pots
array_var cue
int foul
int target
int index
float x
float y
begin function {match}
    if eval (match["shotPending"]) == 0
        return
    endif
    let match["shotPending"] := 0
    let match["breakShot"] := 0
    let pots := match["pots"]
    let balls := match["balls"]
    let cue := balls[0]
    let foul := (pots[0]) >= 0 || (match["firstHit"]) != (match["lowest"]) || (match["offTable"])
    if eval (match["shotPots"]) == 0 && (match["railAfter"]) == 0
        let foul := 1
    endif
    if eval foul
        let match["inhand"] := 1
        let cue[4] := 0
        let match["notice"] := "Foul. Ball in hand."
        if eval (pots[9]) >= 0
            ; Try the foot spot, then search the cloth for a clear spot.
            let ball := balls[9]
            let x := 750
            let y := 250
            while (Call (match["valid"]) balls x y) == 0 && index < 720
                let x := 37 + (index % 36) * 26
                let y := 16 + (Floor (index / 36)) * 24
                let index += 1
            loop
            let ball[0] := x
            let ball[1] := y
            let ball[4] := 1
        endif
    elseif eval (pots[9]) >= 0
        let match["finished"] := 1
        let match["winner"] := match["turn"]
        let match["notice"] := "Nine ball down. Rack won."
        return
    elseif eval (match["shotPots"]) > 0
        let match["notice"] := "Legal pot. Shoot again."
    else
        let match["notice"] := "No pot."
    endif
    if eval (foul || (match["shotPots"]) == 0) && ((match["mode"]) == 2 || (match["mode"]) == 4)
        let match["turn"] := 1 - (match["turn"])
    endif
    let match["aiWait"] := 0
    let target := 1
    let match["lowest"] := 0
    while target <= 9 && (match["lowest"]) == 0
        let ball := balls[target]
        if eval ball[4]
            let match["lowest"] := target
        endif
        let target += 1
    loop
end
'''
