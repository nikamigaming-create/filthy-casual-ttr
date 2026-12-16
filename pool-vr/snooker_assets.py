"""Prepare the six-red swatches and native per-reference texture swaps."""
import struct

COLOURS = {"red":(174,12,18),"yellow":(245,199,25),"green":(19,115,64),
           "brown":(116,62,40),"blue":(28,82,182),"pink":(227,128,148),"black":(22,21,25)}


def snooker_surfaces(udf):
    # Authored, uncompressed 4x4 diffuse swatches. Keep each owned ball's stock normal map.
    textures = udf.parents[2]/"textures/FilthyCasualPool/Snooker"
    textures.mkdir(parents=True,exist_ok=True)
    header = struct.pack('<31I',124,0x100f,4,4,16,0,0,*([0]*11),
                         32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000,0x1000,0,0,0,0)
    for name,(red,green,blue) in COLOURS.items():
        (textures/(name+'.dds')).write_bytes(b'DDS '+header+bytes([blue,green,red,255])*16)
    script=['ref ballRef','int iBall','int enabled','begin function {ballRef, iBall, enabled}']
    for i in range(1,13):
        block={5:"pool5ball:0",8:"pool8ball:0",10:"pool10ball:0"}.get(i,"pool2ball:0")
        colour="red" if i<=6 else list(COLOURS)[i-6]
        script.extend([('    if' if i==1 else '    elseif')+f' eval iBall == {i}',
                       '        if eval enabled',
                       f'            SwapTextureOnRef ballRef "{block}" "FilthyCasualPool\\Snooker\\{colour}"',
                       '        else',
                       f'            SwapTextureOnRef ballRef "{block}" "Minigames\\Pool\\ball{i:02}"',
                       '        endif'])
    (udf/'SnookerPaint.txt').write_text('\n'.join(script+['    endif','end','']),encoding='utf-8')
    name=udf/'DrawBalls.txt'
    source=name.read_text()
    anchor='            if eval (Call fnMotion rBall 4) == 1'
    if source.count(anchor)!=1: raise ValueError('Unsupported native ball motion guard')
    source=source.replace('            if eval rBall.GetDisabled','            if eval rBall.GetDisabled\n                if eval (aLP["rules"]) == 2\n                    let aPaint[iBall] := 0\n                endif')
    source=source.replace('begin function {aLP}','array_var aPaint\nbegin function {aLP}\n    if eval (aLP["rules"]) == 2\n        let aPaint := aLP["snookerPainted"]\n    endif')
    name.write_text(source.replace(anchor,anchor+'''
                if eval (aLP["rules"]) == 2 && iBall >= 1 && iBall <= 12
                    if eval (aPaint[iBall]) == 0
                        Call (aLP["paintBall"]) rBall iBall 1
                        let aPaint[iBall] := 1
                    endif
                endif'''),encoding='utf-8')
