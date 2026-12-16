"""Fail the native game tests if add-ons introduce their own sockets."""
from pathlib import Path
import pefile
import zipfile
import hashlib
root=Path(__file__).resolve().parents[1]
mods=Path('D:/TTWVR/Filthy Flashlight/mods')
modules={'Pool':'pool-vr','Vehicles':'vehicle-vr','Enclave':'enclave-vr'}

def inspect_dll(name,data):
    pe=pefile.PE(data=data,fast_load=True)
    pe.parse_data_directories(directories=[1,13])
    for directory in ('DIRECTORY_ENTRY_IMPORT','DIRECTORY_ENTRY_DELAY_IMPORT'):
        for module in getattr(pe,directory,[]):
            if module.dll.lower() in (b'ws2_32.dll', b'wsock32.dll'):
                raise RuntimeError('Unexpected socket import in '+name)
    pe.close()

def check(candidate=None):
    # The installer gate always compares the authored modules byte for
    # byte. A private overlay instead verifies the staged headset manifest.
    if candidate is not None:
        for path in candidate.values():
            inspect_dll(path.name,path.read_bytes())
    with zipfile.ZipFile(root/'outputs/Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as z:
        for name in z.namelist():
            if name.lower().endswith('.dll'):inspect_dll(name,z.read(name))
        for kind,folder in modules.items():
            dll='FilthyCasual'+kind+'.dll'
            package,=[n for n in z.namelist() if n.endswith('/'+dll)]
            payload=z.read(package)
            built=(root/'build'/folder/dll).read_bytes()
            if candidate is not None:
                payload=candidate[dll.lower()].read_bytes()
            if payload!=built:raise RuntimeError('Stale '+dll)
            print(dll,hashlib.sha256(payload).hexdigest())
    for location in [mods/'FC Private Playtest',*mods.glob('Filthy Casuals for TTR 1.2 * Gameplay candidate')]:
        for file in (location/'NVSE/Plugins').glob('Filthy*.dll'):inspect_dll(str(file),file.read_bytes())

if __name__=='__main__':check()
