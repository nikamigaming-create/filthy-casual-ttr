"""Survey merchant refs and linked chests from TTW's local winning overrides."""
from wastes.crosscountry.records import *
import json

def scan():
    bases={}
    refs={}
    chests={}
    for src in sources():
        for kind in (b'NPC_',b'CREA',b'CONT'):
            for i,raw in src.named(kind):
                a=dict(raw)
                b=a.get(b'AIDT',bytes(20))
                bases[i]=(text(a.get(b'EDID',b'')),text(a.get(b'FULL',b'')),b.hex() if kind!=b'CONT' else a.get(b'DATA',b'').hex())
        for tag,i,fl,path,m,p,n in src.scan((b'WRLD',b'CELL')):
            if tag not in (b'ACHR',b'ACRE',b'REFR'):continue
            if not fl&0x400 or fl&0x20:
                refs.pop(i,None)
                chests.pop(i,None)
                continue
            a=dict(fields(body(m,fl,p,n)))
            if b'NAME' not in a:continue
            base=src.form(a[b'NAME'])
            if tag!=b'REFR':
                refs[i]=[base,src.form(a.get(b'XMRC',bytes(4))),text(a.get(b'EDID',b''))]
            elif base in bases:chests[i]=[base,text(a.get(b'EDID',b''))]
    data=[]
    for i,(b,c,r) in sorted(refs.items()):
        if not c:continue
        container,key=chests.get(c,(0,''))
        data.append([hex(i),*bases.get(b,('','','')),r,hex(c),key,*bases.get(container,('','',''))])
    out=ROOT/'work/archery'
    out.mkdir(exist_ok=True,parents=True)
    (out/'shops.json').write_text(json.dumps(data,indent=1))
    print('Linked merchant refs',len(data),'Available chests',len(chests))


# Explicit allowlist. Resolve through the winning merchant links, since the
# chest's origin master can differ from either its owner or its contents.
SHELVES={
 'travel':"""NCRCFCarter 188Michelle VCFHCarlMayes JacobstownCalamity vMOLacey
 NVProspectorMerchantPrimmDen Sydney SeagraveHolmes KnickKnack CrazyWolfgang
 DLC04Panada""",
 'general':"""GSChet PrimmJohnsonNash CliffBriscoe CrimsonCaravanBlake WestsideMiguel
 SarahWeintraub FortDaleBarton VES09Merchant01 LydiaMontenegro TheFamilyKarl
 MoiraBrown Tulip Pronto DLC04Haley""",
 'outfitter':"""188NCRMerchant SupplyOfficerContreras VFSMick VHDQuartermasterBardon
 VRRCGreatKhanaArmoryHF 188Alexander NVDLC02Joshua NVDLC04Merchant Flak
 ChiefGustavo LuckyHarith SmilingJack DLC01Friday""",
 'tech':"""HVTorres VFSGloriaVanGraff NVDLC03SinkMainComputerTalker KnightSergeantDurga""",
 'specialist':"""GunRunnerProtectron MichaelMasters""",
}
# arrow, bolt, Ashfall, Bluewire, Whistler, weapon availability (bit per weapon)
QUOTA={
 'travel':(12,8,0,0,2,0),
 'general':(22,14,2,0,4,1),
 'outfitter':(32,26,5,2,6,7),
 'tech':(14,24,0,5,3,6),
 'specialist':(40,32,6,4,8,23),
}
def write_index():
    data=json.loads((ROOT/'work/archery/shops.json').read_text())
    found=set()
    out=['#pragma once','// Generated from TTW XMRC links by archery/traders.py. No CONT overrides.',
         'namespace archery {','struct Seller {const char *mod,*id,*key; int arrows,bolts,fire,pulse,swift,rack;};',
         'inline constexpr Seller sellers[]{']
    def row(m,key,ident,tier):
        mod=m.replace('"','')
        assert (mod,ident) not in found
        found.add((mod,ident))
        out.append('    {"%s","%06X","%s",%s},'%(mod,ident,key,','.join(map(str,QUOTA[tier]))))
    for tier,keys in SHELVES.items():
        for key in keys.split():
            entries=[a for a in data if a[1]==key]
            assert len(entries)==1,key
            a=entries[0]
            assert int.from_bytes(bytes.fromhex(a[3])[8:12],'little')&1,(a[1],a[3])
            assert int(a[9][:2],16)&2,(a[1],a[9])
            i=int(a[5],16)
            row(MASTERS[i>>24],key,i&0xffffff,tier)
    from wastes.crosscountry.witnesses import REGIONS,form
    for r in REGIONS:
        row('FCTheLongHaul.esp',r.key+'Vendor',form(r,16)&0xffffff,'outfitter' if r.number in (3,7) else 'general')
    out.extend(['};','}'])
    path=Path(__file__).with_name('sellers.hpp')
    content='\n'.join(out)+'\n'
    if not path.exists() or content!=path.read_text():path.write_text(content,encoding='ascii')
    print(len(found),'unique inventories including the eight optional regional vendors')

if __name__=='__main__':
    scan()
    write_index()
