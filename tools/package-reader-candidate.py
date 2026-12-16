"""Build the local 1.2 reader overlay for the matching private MO2 QA install."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from book_discovery_esp import with_closed_book

root=Path(__file__).resolve().parents[1]
out=root/'outputs'
source=out/'Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'
book='Filthy Casual Controls Book.esp'
target=out/'FC-Reader-LOCAL.zip'
temp=target.with_suffix('.tmp.zip')
with source.open('rb') as stream:
    digest=sha256()
    for block in iter(lambda:stream.read(1024*1024),b''):
        digest.update(block)
if digest.hexdigest()!='59d226d36b737f32c1145a6eba99413bcc55e939edbfb01480ef2628e0c7e9a2':
    raise ValueError('Recheck the reader against the changed base archive')
with ZipFile(source) as base:
    files={book:with_closed_book(base.read('ControlsBook/'+book))}
for dest in ('SeatedControls.dll','FilthyFieldComfort.dll','SeatedControls/SeatedInput.dll'):
    files['NVSE/Plugins/'+dest]=(root/'build'/Path(dest).name).read_bytes()
try:
    with ZipFile(temp,'w',compression=ZIP_DEFLATED) as payload:
        for name,data in files.items():
            payload.writestr(name,data)
    with ZipFile(temp) as check:
        if set(check.namelist())!=set(files) or any(check.read(n)!=data for n,data in files.items()):
            raise ValueError('Reader verification failed')
    temp.replace(target)
    print(target,sha256(target.read_bytes()).hexdigest())
finally:
    temp.unlink(missing_ok=True)
