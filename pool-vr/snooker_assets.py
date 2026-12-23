"""Prepare the six-red swatches and native per-reference texture swaps."""
import struct

# Aged, sun-yellowed saloon snooker resin colors (not factory-new glossy swatches)
COLOURS = {"red":(146,24,24),"yellow":(204,166,42),"green":(28,94,54),
           "brown":(102,58,38),"blue":(34,74,142),"pink":(184,114,122),"black":(26,25,24)}


def snooker_surfaces(udf):
    # Authored, uncompressed 32x32 scuffed/chalk-dusted diffuse textures. Keep stock normal maps.
    textures = udf.parents[2]/"textures/FilthyCasualPool/Snooker"
    textures.mkdir(parents=True,exist_ok=True)
    dim = 32
    header = struct.pack('<31I',124,0x100f,dim,dim,dim*4,0,0,*([0]*11),
                         32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000,0x1000,0,0,0,0)
    for idx,(name,(red,green,blue)) in enumerate(COLOURS.items()):
        buf = bytearray(dim*dim*4)
        seed = (idx + 1) * 1103515245
        for i in range(dim*dim):
            seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
            n = ((seed >> 16) & 255) / 255.0
            # Subtle phenolic scuffs and pale blue-gray chalk dust specks
            if n > 0.94:
                r, g, b = min(255, red + 26), min(255, green + 28), min(255, blue + 24)
            else:
                k = 0.88 + 0.20 * n
                r, g, b = int(red * k), int(green * k), int(blue * k)
            buf[i*4:i*4+4] = bytes((max(0,min(255,b)), max(0,min(255,g)), max(0,min(255,r)), 255))
        (textures/(name+'.dds')).write_bytes(b'DDS '+header+bytes(buf))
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
