"""Build the optional saloon furnishings recipes from the user's FalloutNV.esm."""
from pathlib import Path
import argparse, struct, sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pool-vr"))
from equipment_assets import group, master_records, record, sub, subrecords, z

# Stable local IDs. The output is the actual inventory base used by the game.
# Source FormIDs are resolved and checked in the required FalloutNV master.
RECIPES = (
    (0x801, "TinPlate", 0x2541C, 10, ((0x31944,1),)),
    (0x802, "MetalSpoon", 0x340BC, 10, ((0x5B6CA,2),)),
    (0x803, "DrinkingGlass", 0x5B633, 15, ((0x22103,2),)),
    (0x804, "CoffeeMug", 0x3406C, 20, ((0x340A0,2),(0x2210A,1))),
    (0x805, "Clipboard", 0x25238, 15, ((0xA9E70,2),(0x31944,1),(0x2210A,1))),
    (0x806, "PoolCue", 0x4346, 30, ((0x1B01F,2),(0x2210C,1),(0x2210A,1))),
)
U32 = struct.Struct("<I").pack
WORKBENCH, TEMPLATE = 0x13b2c1,0x140a67
SUBCATEGORY = 0x01000800

def build(master, output):
    ids={WORKBENCH,TEMPLATE}
    for _,_,product,_,materials in RECIPES:
        ids.add(product)
        ids.update(i for i,_ in materials)
    base=master_records(master,ids)
    if base[WORKBENCH][1][b"EDID"] != b"WorkbenchRecipes\0":
        raise ValueError("Wrong native workbench category")
    skill,_,category,_=struct.unpack("<4I",base[TEMPLATE][1][b"DATA"])
    if category!=WORKBENCH or base[TEMPLATE][0]!=b"RCPE":
        raise ValueError("Wrong recipe template")
    entries=[]
    for local,edid,product,level,materials in RECIPES:
        kind,definition=base[product]
        if kind not in (b"MISC",b"WEAP") or b"FULL" not in definition or b"MODL" not in definition:
            raise ValueError(f"Product is not a modeled inventory item {edid}")
        body=sub("EDID",z("FCWorkshopMake"+edid))+sub("FULL",definition[b"FULL"])
        body+=sub("DATA",struct.pack("<4I",skill,level,WORKBENCH,SUBCATEGORY))
        for form,count in materials:
            if form==product or count<1 or base[form][0]!=b"MISC":
                raise ValueError(f"Invalid ingredient in {edid}")
            body+=sub("RCIL",U32(form))+sub("RCQY",U32(count))
        body+=sub("RCOD",U32(product))+sub("RCQY",U32(1))
        entries.append(record("RCPE",0x01000000+local,body))
    subcat=record("RCCT",SUBCATEGORY,sub("EDID",z("FCWorkshopSaloonSupplies"))+
                  sub("FULL",z("Saloon Supplies"))+sub("DATA",b"\1"))
    # TES4 HEDR counts records and groups following the file header.
    header=sub("HEDR",struct.pack("<fII",1.34,len(entries)+3,0x807))
    header+=sub("CNAM",z("astr0h"))+sub("MAST",z("FalloutNV.esm"))+sub("DATA",bytes(8))
    data=record("TES4",0,header)+group(b"RCCT",0,subcat)+group(b"RCPE",0,b"".join(entries))
    # Read the serialized file through the same binary parser used for load-order auditing.
    from catalog_coverage import records
    output.parent.mkdir(parents=True,exist_ok=True)
    candidate=output.with_suffix(".tmp")
    candidate.write_bytes(data)
    found={}
    for tag,fid,_,payload in records(candidate):
        if tag=="RCPE":
            values=list(subrecords(payload)); found[fid&0xffffff]=[(k,struct.unpack("<I",v)[0])
                for k,v in values if k in (b"RCIL",b"RCQY",b"RCOD")]
    for local,_,product,_,materials in RECIPES:
        expected=[pair for form,count in materials for pair in [(b"RCIL",form),(b"RCQY",count)]]
        if found.get(local)!=expected+[(b"RCOD",product),(b"RCQY",1)]:
            raise ValueError("Serialized ingredients or product changed")
    candidate.replace(output)
    print(f"Verified {len(entries)} native workbench recipes in {output.name}")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    build(args.master,args.output)
