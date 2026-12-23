"""Build native CRT button art into the owned RaceSexMenu used by both TTW openings."""
import hashlib
from PIL import Image, ImageDraw
from tools.race_payload import LOOKS, FAMILIES

MENU = r"menus\chargen\race_sex_menu.xml"
TTW34_MENU = "1c5e9daa5aa5eb9ae11044718874d0d27cb3665ec994487b2cc77a828805af98"
BADGES = ("Ghoul", "Mutant", "Robot")
BONUSES = (("+1END","-1PER"),("+2STR","-2INT"),("+12DT","-2CHA"))
STAT_X, STAT_W = 159, 160


def write_tile(path, mask, width, height):
    # The menu renders a rectangle from (0,0) at 1:1 XML units. Its width
    # and height crop the source instead of stretching the whole texture.
    size = tuple(1 << (value-1).bit_length() for value in (width,height))
    alpha = Image.new("L", size)
    alpha.paste(mask.resize((width,height),Image.Resampling.LANCZOS),(0,0))
    image = Image.new("RGBA",size,"white")
    image.putalpha(alpha)
    image.save(path)


def stats(path, pair):
    # At the actual eye resolution the original font loses the minus sign
    # in the stripe of glare on the glass. Use double-height horizontal
    # strokes for both signs and the terminal's colour for all characters.
    alphabet = {
        '+':(0,4,4,31,31,4,4), '-':(0,0,0,31,31,0,0),
        '1':(4,12,4,4,4,4,14), '2':(14,17,1,2,4,8,31),
        '4':(2,6,10,18,31,2,2), 'E':(31,16,16,30,16,16,31),
        'N':(17,25,25,21,19,19,17), 'D':(30,17,17,17,17,17,30),
        'P':(30,17,17,30,16,16,16), 'R':(30,17,17,30,20,18,17),
        'S':(15,16,16,14,1,1,30), 'T':(31,4,4,4,4,4,4),
        'I':(14,4,4,4,4,4,14), 'C':(14,17,16,16,16,17,14),
        'H':(17,17,17,31,17,17,17), 'A':(14,17,17,31,17,17,17),
    }
    mask = Image.new("L", (512,128))
    d = ImageDraw.Draw(mask)
    for index, group in enumerate(pair):
        for k, char in enumerate(group):
            for r,bits in enumerate(alphabet[char]):
                for c in range(5):
                    if bits & (16 >> c):
                        x = 5 + 268*index + 48*k + 8*c + 2*(k>1)
                        y = 16 + 14*r
                        d.rectangle((x,y,x+8,y+14),255)
    write_tile(path,mask,STAT_W,36)


def button(path, badge):
    # White alpha masks inherit the live terminal phosphor colour and brightness.
    mask = Image.new("L", (640, 64))
    d = ImageDraw.Draw(mask)
    d.polygon([(0, 10), (10, 0), (629, 0), (639, 10), (639, 53),
               (629, 63), (10, 63), (0, 53)], fill=26, outline=132, width=3)
    d.line((66, 7, 66, 56), 112, 2)
    if badge == "Ghoul":
        for a in (30, 150, 270):
            d.pieslice((9, 5, 61, 57), a, a + 60, 255)
        d.ellipse((23, 19, 47, 43), 0)
        d.ellipse((29, 25, 41, 37), 255)
    elif badge == "Mutant":
        # Knuckles, thumb, palm, cuff.
        for i, top in enumerate((15, 8, 10, 15)):
            d.rounded_rectangle((12 + 11*i, top, 20 + 11*i, 30), radius=2, fill=255)
        d.polygon([(12, 34), (33, 34), (33, 43), (38, 43),
                   (38, 34), (55, 34), (45, 48), (20, 48)], fill=255)
        d.rectangle((21, 52, 45, 57), 255)
    else:
        d.pieslice((13, 7, 57, 52), 180, 360, 255)
        d.rectangle((12, 25, 58, 47), 255)
        d.rectangle((18, 26, 52, 35), 0)
        d.rectangle((29, 28, 41, 33), 255)
        d.rectangle((21, 51, 49, 56), 255)
    write_tile(path,mask,320,32)


def layout(raw):
    if hashlib.sha256(raw).hexdigest() != TTW34_MENU:
        raise ValueError("Unrecognized TTW RaceSexMenu. Preserve the installed UI.")
    xml = raw.decode("latin1")
    # Use the game's own rows. All targets, navigation, selection, and sounds
    # still belong to the engine. No fixed list index or synthetic click zone.
    start = xml.index('<template name="RSM_list_item_template">')
    end = xml.index("</template>", start)
    row = xml[start:end]
    row = row.replace('<_selected>', '<_fcSpecies> 0 </_fcSpecies>\r\n\t\t\t<_selected>')
    row = row.replace('<text name="RSM_list_item_text">','''<text name="RSM_list_item_text">
            <visible><copy src="parent()" trait="_is_header"/><eq> 0 </eq>
                <or><copy src="RaceSexMenu" trait="user0"/><neq> 1 </neq></or>
                <or><copy src="RaceSexMenu" trait="_fcPreview"/><eq> 0 </eq></or></visible>''')
    # The longest label ends within one glyph of the edge. On species rows
    # only, a smaller square releases six units for the label's left inset
    # while leaving a clear gap on both sides of the final letter.
    for axis in ('width','height'):
        row = row.replace(f'<{axis}> 20 </{axis}>',f'''<{axis}><copy> 20 </copy>
            <sub><copy> 6 </copy><onlyif src="parent()" trait="_fcSpecies"/></sub></{axis}>''',1)
    row = row.replace('<x> 8 </x>', '''<x><copy> 8 </copy><add><copy> 292 </copy>
        <onlyif src="parent()" trait="_fcSpecies"/></add></x>''')
    row = row.replace('<copy src="sibling(RSM_selection_indicator)" trait="x"/>',
                      '''<copy> 8 </copy><add><copy> 12 </copy>
                        <onlyif src="parent()" trait="_fcSpecies"/></add>''')
    badges = ""
    hints = ""
    for i, badge in enumerate(BADGES, 1):
        badges += fr'''
        <image name="FC_{badge}">
            <filename> Interface\FilthyCasual\Races\{badge}.dds </filename>
            <x> 0 </x><y> 3 </y><width> 320 </width><height> 32 </height>
            <depth> 1 </depth><target> &false; </target>
            <visible><copy src="parent()" trait="_fcSpecies"/><eq> {i} </eq></visible>
            <alpha><copy> 212 </copy><add><copy> 43 </copy>
                <onlyif><copy src="parent()" trait="_selected"/><eq> 2 </eq>
                <or src="parent()" trait="mouseover"/></onlyif></add></alpha>
        </image>'''
    for i, badge in enumerate((*BADGES,'Nightkin'),1):
        condition = f'<copy src="RaceSexMenu" trait="_fcPerk"/><eq> {i} </eq>'
        hints += fr'''
        <image name="FC_{badge}_stats">
            <filename> Interface\FilthyCasual\Races\{badge}Stats.dds </filename>
            <x> {STAT_X} </x><y> 23 </y><width> {STAT_W} </width><height> 36 </height>
            <target> &false; </target><depth> 4 </depth>
            <visible><copy src="RaceSexMenu" trait="user0"/><eq> 1 </eq>
            <and>{condition}</and></visible>
        </image>'''
    row = row.replace("</hotrect>", badges + "\n\t\t</hotrect>")
    xml = xml[:start] + row + xml[end:]
    xml = xml.replace('<hotrect name="RSM_slider_option">',
                      '<hotrect name="RSM_slider_option"><_fcMirror> 0 </_fcMirror>', 1)
    # Keep the two original Next/Done and Back controls. Fixed models don't
    # have human face morphs or hair. Suppress just those editable targets.
    xml = xml.replace("<user0></user0>", """<_fcPreview> 0 </_fcPreview>
    <_fcLook> 0 </_fcLook>
    <_fcPerk> 0 </_fcPerk>
    <_fcCycle> 0 </_fcCycle>
    <_fcFixed>
        <copy src="me()" trait="user0"/><eq> 2 </eq>
        <or><copy src="me()" trait="user0"/><eq> 3 </eq></or>
        <and><copy src="me()" trait="_fcPreview"/><gt> 1 </gt></and>
    </_fcFixed>
    <user0></user0>""", 1)
    hooks = '<eq src="RaceSexMenu" trait="user0"/>'
    xml = xml.replace(hooks, hooks + '''
                <and><copy src="RaceSexMenu" trait="_fcFixed"/><eq> 0 </eq>
                    <or src="me()" trait="_is_header"/></and>''', 1)
    last = xml.rindex(hooks) + len(hooks)
    xml = xml[:last] + '''
                <and><copy src="RaceSexMenu" trait="_fcFixed"/><eq> 0 </eq></and>''' + xml[last:]
    short = ('Ghoul','Mutant','Robot','Glow','Night','Army','Ash','Iron','Rust','Pale',
             'Battle','Rescue','Marked','Metro','Outcast','Cowboy','Vault','Scout')
    for i,(_,name) in enumerate(LOOKS,1):
        hints += f'''
        <text name="FC_header_{i}">
            <x> 28 </x><y> 32 </y><font> 5 </font><depth> 4 </depth>
            <target> &false; </target><string> {short[i-1]} </string>
            <visible><copy src="RaceSexMenu" trait="user0"/><eq> 1 </eq>
            <and><copy src="RaceSexMenu" trait="_fcLook"/><eq> {i} </eq></and></visible>
        </text>'''
        if not FAMILIES[i-1]:
            continue
        hints += f'''
        <text name="FC_preset_{i}">
            <x> 26 </x><y> 82 </y><font> 5 </font><depth> 4 </depth>
            <target> &false; </target><string> {name} </string>
            <visible><copy src="RaceSexMenu" trait="_fcFixed"/>
            <and><copy src="RaceSexMenu" trait="_fcLook"/><eq> {i} </eq></and></visible>
        </text>'''
    for i, (perk, gear) in enumerate((("FEV Muscle", "Mutant armor"),
                                     ("12-28 DT", "No apparel"),
                                     ("Sneak +10", "Mutant armor")), 2):
        condition = f'<copy src="RaceSexMenu" trait="_fcPerk"/><eq> {i} </eq>'
        for page, lines in ((2, (perk, "Rad immunity",gear)),
                            (3, ("No hairstyles", "Back to edit", "Done to save"))):
            for line,string in enumerate(lines):
                hints += f'''
        <text name="FC_info_{i}_{page}_{line}">
            <x> 26 </x><y> {184 + line*47} </y><font> 5 </font><depth> 4 </depth>
            <target> &false; </target><string> {string} </string>
            <visible><copy src="RaceSexMenu" trait="user0"/><eq> {page} </eq>
            <and>{condition}</and></visible>
        </text>'''
    for flag,text in enumerate(("Fixed features","R stick L / R")):
        hints += f'''
        <text name="FC_cycle_{flag}">
            <x> 26 </x><y> 126 </y><font> 5 </font><depth> 4 </depth>
            <target> &false; </target><string> {text} </string>
            <visible><copy src="RaceSexMenu" trait="_fcFixed"/>
            <and><copy src="RaceSexMenu" trait="_fcCycle"/><eq> {flag} </eq></and></visible>
        </text>'''
    hints += '''
        <text name="FC_rads">
            <x> 26 </x><y> 233 </y><font> 5 </font><depth> 4 </depth>
            <target> &false; </target><string> Rads heal </string>
            <visible><copy src="RaceSexMenu" trait="user0"/><eq> 3 </eq>
            <and><copy src="RaceSexMenu" trait="_fcPreview"/><eq> 1 </eq></and></visible>
        </text>'''
    xml = xml.replace('</image> <!-- RSM_Background -->', hints + '\n\t\t</image> <!-- RSM_Background -->')
    if (xml.count("_fcPreview") != 5 or xml.count("_fcPerk") != 24 or xml.count("_fcSpecies") != 9
            or xml.count("_fcFixed") != 6+sum(bool(f) for f in FAMILIES) or xml.count("_fcMirror") != 2):
        raise ValueError("Missing native button trait")
    return xml.encode("latin1")


def build(out, raw):
    dest = out / MENU
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(layout(raw))
    art = out / "textures/Interface/FilthyCasual/Races"
    art.mkdir(exist_ok=True, parents=True)
    for name,pair in zip(BADGES,BONUSES):
        button(art / (name + ".dds"), name)
        stats(art / (name + "Stats.dds"), pair)
    stats(art/'NightkinStats.dds',('+1STR','-2INT'))

