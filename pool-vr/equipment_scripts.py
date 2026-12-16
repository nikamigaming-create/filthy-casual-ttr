"""Generate local equipment UDFs from owned upstream scripts and asset metadata.

This module carries no upstream scripts or assets. All rewritten upstream text
is read locally by prepare.py and emitted only into the private build tree.
"""
import json

ESP = 'Filthy Casual Pool Equipment.esp'


def ball_refs():
    return '\n'.join(
        f'    let aRefs[{i}] := GetFormFromMod "{ESP}" "{0x920+i:06X}"'
        for i in range(16))


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unsupported local upstream structure: {old[:80]!r}')
    return text.replace(old, new, 1)


MOTION = '''ref rObject
int iDesiredMotion
int iCurrentMotion
begin function {rObject, iDesiredMotion}
    SetFunctionValue 0
    if eval rObject == 0 || (iDesiredMotion != 2 && iDesiredMotion != 4)
        return
    endif
    ; Persistent AuxVars outlive scene nodes. Read motion before trusting the
    ; cache, so a reloaded dynamic NIF cannot inherit stale keyframe ownership.
    let iCurrentMotion := rObject.GetCollProp (sv_Construct "%e") 8
    if eval iCurrentMotion == 0
        ; Unloaded/missing collision: retry after the scene is present.
        return
    endif
    if eval iCurrentMotion != iDesiredMotion
        ; Owned ball assets contain one rigid body. Use the native recursive
        ; selector, then verify the actual root motion through the public getter.
        rObject.SetCollProp "*" 8 iDesiredMotion
        let iCurrentMotion := rObject.GetCollProp (sv_Construct "%e") 8
    endif
    if eval iCurrentMotion == iDesiredMotion
        if eval (rObject.AuxVarGetFlt "_FC_PoolMotion") != iDesiredMotion
            rObject.AuxVarSetFlt "_FC_PoolMotion" iDesiredMotion
        endif
        SetFunctionValue 1
    endif
end
'''


def draw_balls(source):
    text = replace_once(source, 'array_var aRefs', '''array_var aRefs
array_var aSkips
array_var aPocketed
ref fnMotion
ref fnReturn''')
    text = replace_once(text, '    let aRefs := (aLP["ballRefs"])', '''    let aRefs := (aLP["ballRefs"])
    let aSkips := aLP["equipmentSkip"]
    let aPocketed := aLP["equipmentPocketed"]
    let fnMotion := aLP["equipmentMotion"]
    let fnReturn := aLP["equipmentReturn"]''')
    text = replace_once(text, '        if eval aBall[4]', '''        ; Native-held, pulled or freely placed equipment has exclusive ownership.
        if eval (aSkips[iBall]) == 0
        if eval aBall[4]
            let aPocketed[iBall] := 0
            ; Enable before checking the body. Missing collision retries on the
            ; next draw without ever writing transforms to a dynamic body.
            if eval rBall.GetDisabled
                rBall.SetScale fTableScale
                rBall.Enable
            endif
            if eval (Call fnMotion rBall 4) == 1''')
    text = replace_once(text, '''            if eval rBall.GetDisabled
                rBall.SetScale fTableScale
                rBall.Enable
            endif
        elseif eval rBall.GetDisabled == 0''', '''            endif
        elseif eval rBall.GetDisabled == 0''')
    text = replace_once(text, '''        elseif eval rBall.GetDisabled == 0
            rBall.Disable
        endif
        let iBall += 1''', '''        elseif eval (aPocketed[iBall]) == 0
            ; Keep the real ball available in the return; rules remain inactive.
            if eval (Call fnReturn aLP rBall iBall) == 1
                let aPocketed[iBall] := 1
            endif
        endif
        endif
        let iBall += 1''')
    return text


def clear_table(source, ref_ids):
    # Room setup replaces only authored duplicate scenery. Starting a match must
    # never launch loose objects (including the player's belongings) off a table.
    return 'array_var aLP\nbegin function {aLP}\n    SetFunctionValue 1\nend\n'


def room_decor_script():
    # Exact six authored Prospector table props. Preserve references moved away,
    # taken into inventory, or currently owned by TTR's native hands/pull system.
    defaults = [
        (0x107D75, 240.7471, -240.4354, 3515.5024),
        (0x107D76, 263.7350, -55.8312, 3504.5210),
        (0x107D77, 215., -142., 3514.3694),
        (0x107D78, 209.0564, -144.2034, 3514.6301),
        (0x107D79, 214., -180.0219, 3514.9485),
        (0x107D7A, 212., -148., 3511.6643)]
    lines = ['array_var aLP', 'array_var refs', 'array_var skips',
             'ref rTable', 'ref rObject', 'int i',
             'begin function {}', '    SetFunctionValue 0',
             '    let rTable := StringToRef "00107D7B"',
             '    if eval (rTable.GetParentCell) != (player.GetParentCell)',
             '        return', '    endif',
             '    let aLP := ar_Construct StringMap',
             '    let aLP["table"] := rTable',
             '    let aLP["equipmentInitializing"] := 1',
             '    let refs := ar_Construct Array', '    let skips := ar_Construct Array',
             '    let i := 0', '    while i < 16',
             '        let refs[i] := 0', '        let skips[i] := 1',
             '        let i += 1', '    loop']
    for i,(fid,*_) in enumerate(defaults):
        lines.append(f'    let refs[{i}] := StringToRef "{fid:08X}"')
    lines += ['    let aLP["ballRefs"] := refs', '    let aLP["equipmentSkip"] := skips',
              '    DispatchEvent "FC:PoolEquipmentCheck" aLP']
    for i,(fid,x,y,z) in enumerate(defaults):
        lines += [f'    let rObject := refs[{i}]',
                  '    if eval rObject && (rObject.AuxVarGetFlt "_FC_RoomDecorReplaced") == 0',
                  f'        if eval (skips[{i}]) != 0', '            return', '        endif',
                  '        if eval rObject.GetDisabled == 0 && (rObject.GetParentCell) == (rTable.GetParentCell)',
                  f'            if eval ((abs ((rObject.GetPos X) - {x:.6f})) < 20 && (abs ((rObject.GetPos Y) - {y:.6f})) < 20 && (abs ((rObject.GetPos Z) - {z:.6f})) < 15) || ((rObject.GetDistance rTable) < 300 && (rObject.GetPos Z) < 3495 && (rObject.GetPos Z) > 3410)',
                  '                rObject.Disable',
                  '                rObject.AuxVarSetFlt "_FC_RoomDecorReplaced" 1',
                  '            endif', '        endif',
                  '    endif']
    return '\n'.join(lines + ['    SetFunctionValue 1', 'end', ''])


def generate(udf, source, root):
    """Emit scripts after verifying the owned-equipment manifest is present."""
    manifest_path = root / 'work/pool-equipment/equipment-manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest['esp'] != ESP:
        raise ValueError('Equipment ESP does not match the script contract')
    placements = manifest['placements']
    ref_ids = [int(p['id'], 16) if isinstance(p['id'], str) else p['id']
               for p in placements]
    if not set(range(0x920, 0x930)).issubset(ref_ids):
        raise ValueError('Equipment manifest must contain all sixteen real balls')
    def write(name, text):
        (udf / name).write_text(text, encoding='utf-8')
    write('EquipmentMotion.txt', MOTION)
    validate = ['ref rObject', 'begin function {}', '    SetFunctionValue 0']
    for fid in ref_ids:
        validate += [f'    let rObject := GetFormFromMod "{ESP}" "{fid:06X}"',
                     '    if eval rObject == 0', '        return', '    endif']
    write('EquipmentValidate.txt', '\n'.join(validate + ['    SetFunctionValue 1', 'end', '']))
    write('DrawBalls.txt', draw_balls((source / 'DrawBalls.txt').read_text()))
    write('ClearTable.txt', clear_table((source / 'ClearTable.txt').read_text(), ref_ids))
    write('EquipmentReturn.txt', return_script(manifest['pocket_positions']))
    write('EquipmentInit.txt', init_script(manifest, write))
    write('RoomDecor.txt', room_decor_script())


def return_script(positions):
    if len(positions) != 16:
        raise ValueError('Return tray needs sixteen supported ball-center positions')
    lines = ['array_var aLP', 'ref rObject', 'ref rTable', 'int index',
             'float x', 'float y', 'float z', 'float yaw', 'float cs',
             'float sn', 'float scale', 'float wx', 'float wy', 'float wz',
             'begin function {aLP, rObject, index}',
             '    SetFunctionValue 0',
             '    let rTable := aLP["table"]',
             '    if eval rObject == 0 || rTable == 0',
             '        return', '    endif']
    for i, (x, y, z) in enumerate(positions):
        lines += [f'    {"if" if i == 0 else "elseif"} eval index == {i}',
                  f'        let x := {x:.6f}', f'        let y := {y:.6f}',
                  f'        let z := {z:.6f}']
    lines += ['    else', '        return', '    endif',
              '    let yaw := rTable.GetAngle Z',
              '    let cs := fcos yaw', '    let sn := fsin yaw',
              '    let scale := rTable.GetScale',
              '    let wx := (rTable.GetPos X) + (x * cs + y * sn) * scale',
              '    let wy := (rTable.GetPos Y) + (0 - x * sn + y * cs) * scale',
              '    let wz := (rTable.GetPos Z) + z * scale',
              '    ; A disabled ref has no collision to verify. Enable once and',
              '    ; leave completion pending until its body is available.',
              '    if eval rObject.GetDisabled',
              '        rObject.Enable', '    endif',
              '    if eval (Call (aLP["equipmentMotion"]) rObject 4) != 1',
              '        return', '    endif',
              '    rObject.SetPosEx wx wy wz',
              '    if eval (Call (aLP["equipmentMotion"]) rObject 2) == 1',
              '        SetFunctionValue 1', '    endif',
              'end', '']
    return '\n'.join(lines)


def init_script(manifest, write=None):
    version = int(manifest['placement_version'])
    lines = ['array_var aLP', 'array_var aRefs', 'array_var aSkips',
             'array_var aPocketed', 'ref rObject', 'ref rTable', 'int i',
             'float cs', 'float sn', 'float yaw', 'float scale',
             'float wx', 'float wy', 'float wz',
             'begin function {}', '    SetFunctionValue 0', '    let rTable := StringToRef "00107D7B"',
             '    if eval rTable == 0 || (rTable.GetParentCell) != (player.GetParentCell)', '        return', '    endif',
             '    if eval (rTable.GetCollProp (sv_Construct "%e") 8) == 0', '        return', '    endif',
             '    if eval (Call (CompileScript "FilthyCasualPool/RoomDecor.txt")) != 1', '        return', '    endif',
             '    let aLP := ar_Construct StringMap',
             '    let aLP["table"] := rTable',
             '    let aLP["equipmentInitializing"] := 1',
             '    let aRefs := ar_Construct Array', ball_refs(),
             '    let aSkips := ar_Construct Array',
             '    let aPocketed := ar_Construct Array', '    let i := 0',
             '    while i < 16', '        let aSkips[i] := 1',
             '        let aPocketed[i] := 0', '        let i += 1', '    loop',
             '    let aLP["ballRefs"] := aRefs',
             '    let aLP["equipmentSkip"] := aSkips',
             '    let aLP["equipmentPocketed"] := aPocketed',
             '    DispatchEvent "FC:PoolEquipmentCheck" aLP',
             '    let i := 0', '    while i < 16',
             '        let rObject := aRefs[i]',
             '        if eval rObject && (aSkips[i]) == 0 && (rObject.AuxVarGetFlt "_FC_PoolMotion") == 4',
             '            Call (CompileScript "FilthyCasualPool/EquipmentMotion.txt") rObject 2',
             '        endif', '        let i += 1', '    loop',
             '    let yaw := rTable.GetAngle Z', '    let cs := fcos yaw',
             '    let sn := fsin yaw', '    let scale := rTable.GetScale']
    # Migration is limited to untouched cues at their previous default table.
    # Query native ownership independently from the sixteen game balls.
    lines += ['    let i := 0', '    while i < 16',
              '        let aRefs[i] := 0', '        let aSkips[i] := 1',
              '        let i += 1', '    loop']
    migrations = [entry["id"] for entry in manifest["placements"] if entry.get("migrate_from_world")]
    if len(migrations) > 16:
        raise ValueError("Native ownership batch holds at most sixteen references")
    for i, fid in enumerate(migrations):
        lines.append(f'    let aRefs[{i}] := GetFormFromMod "{ESP}" "{fid:06X}"')
    lines += ['    DispatchEvent "FC:PoolEquipmentCheck" aLP']
    # Recover only loose equipment from the near-table floor. Use independent
    # ownership batches so the original migration arrays stay intact.
    loose = [entry["id"] for entry in manifest["placements"]
             if entry["kind"] in ("cue", "rack", "chalk", "ball")]
    for offset in range(0,len(loose),16):
        batch = loose[offset:offset+16]
        lines += ['    let aLP["floorRefs"] := ar_Construct Array']
        for slot, raw in enumerate(batch):
            fid = int(raw,16) if isinstance(raw,str) else raw
            lines.append(f'    let aLP["floorRefs"][{slot}] := GetFormFromMod "{ESP}" "{fid:06X}"')
        lines += ['    Call (CompileScript "FilthyCasualPool/RecoverFloor.txt") rTable (aLP["floorRefs"])']
    if write:
        write('RecoverFloor.txt', RECOVER_FLOOR)
    placement_start = len(lines)
    sections = []
    for entry in manifest['placements']:
        section_start = len(lines)
        fid = int(entry['id'], 16) if isinstance(entry['id'], str) else entry['id']
        if entry.get('migrate_from_world'):
            ox, oy, oz = entry['migrate_from_world']
            slot = migrations.index(fid)
            lines += [f'    let rObject := aRefs[{slot}]',
                      f'    if eval rObject && (rObject.AuxVarGetFlt "_FC_PoolPlaced") < {version} && rObject.GetDisabled == 0',
                      f'        if eval (aSkips[{slot}]) != 0', '            return', '        endif',
                      '        if eval (rObject.GetParentCell) == (rTable.GetParentCell)',
                      f'            if eval (abs ((rObject.GetPos X) - {ox:.6f})) < 6 && (abs ((rObject.GetPos Y) - {oy:.6f})) < 6 && (abs ((rObject.GetPos Z) - {oz:.6f})) < 6',
                      '                rObject.Disable', '            endif', '        endif', '    endif']
        x, y, z = entry['local']
        pitch, roll, heading = entry.get('rotation_degrees', [0, 0, 0])
        lines += [f'    let rObject := GetFormFromMod "{ESP}" "{fid:06X}"',
                  f'    if eval rObject && (rObject.AuxVarGetFlt "_FC_PoolPlaced") < {version}',
                  '        ; Initially-disabled staging refs are placed once. An enabled',
                  '        ; ref may already be native-held or user-moved: preserve it.',
                  '        if eval rObject.GetDisabled',
                  f'        let wx := (rTable.GetPos X) + ({x:.6f} * cs + {y:.6f} * sn) * scale',
                  f'        let wy := (rTable.GetPos Y) + (0 - {x:.6f} * sn + {y:.6f} * cs) * scale',
                  f'        let wz := (rTable.GetPos Z) + {z:.6f} * scale',
                  '        rObject.MoveTo rTable (wx - (rTable.GetPos X)) (wy - (rTable.GetPos Y)) (wz - (rTable.GetPos Z))',
                  f'        rObject.SetAngle X {pitch:.6f}',
                  f'        rObject.SetAngle Y {roll:.6f}',
                  f'        rObject.SetAngle Z (yaw + {heading:.6f})',
                  f'        rObject.SetScale {float(entry.get("scale", 1)):.6f}',
                  '        rObject.Enable',
                  '        endif',
                  f'        rObject.AuxVarSetFlt "_FC_PoolPlaced" {version}',
                  '    endif']
        sections.append(lines[section_start:])
    # Keep each CompileScript buffer below xNVSE's0x4000 limit. The placement
    # chunks are generated locally, with the same one-time ownership contract.
    if write is None:
        return '\n'.join(lines + ['    SetFunctionValue 1', 'end', ''])
    lines = lines[:placement_start]
    for n in range(0, len(sections), 6):
        name = f'EquipmentPlace{n//6}.txt'
        chunk = ['array_var aLP', 'array_var aRefs', 'array_var aSkips',
                 'ref rTable', 'ref rObject', 'float cs', 'float sn', 'float yaw',
                 'float scale', 'float wx', 'float wy', 'float wz',
                 'begin function {aLP}', '    SetFunctionValue 0',
                 '    let rTable := aLP["table"]',
                 '    let aRefs := aLP["ballRefs"]',
                 '    let aSkips := aLP["equipmentSkip"]',
                 '    let yaw := rTable.GetAngle Z', '    let cs := fcos yaw',
                 '    let sn := fsin yaw', '    let scale := rTable.GetScale']
        for part in sections[n:n+6]: chunk += part
        write(name, '\n'.join(chunk + ['    SetFunctionValue 1', 'end', '']))
        lines += [f'    if eval (Call (CompileScript "FilthyCasualPool/{name}") aLP) != 1',
                  '        return', '    endif']
    return '\n'.join(lines + ['    SetFunctionValue 1', 'end', ''])

RECOVER_FLOOR = """ref tbl
ref item
array_var refs
array_var skips
array_var checkData
int i
begin function {tbl, refs}
    let checkData := ar_Construct StringMap
    let skips := ar_Construct Array
    while i < 16
        let skips[i] := 1
        let i += 1
    loop
    let checkData["table"] := tbl
    let checkData["equipmentInitializing"] := 1
    let checkData["ballRefs"] := refs
    let checkData["equipmentSkip"] := skips
    DispatchEvent "FC:PoolEquipmentCheck" checkData
    let i := 0
    while i < (ar_Size refs)
        let item := refs[i]
        if eval item && (skips[i]) == 0 && item.GetDisabled == 0 && (item.GetParentCell) == (tbl.GetParentCell)
            if eval (item.GetDistance tbl) < 300 && (item.GetPos Z) > 3410 && (item.GetPos Z) < 3495
                item.Disable
                item.AuxVarSetFlt "_FC_PoolPlaced" 0
            endif
        endif
        let i += 1
    loop
end
"""
