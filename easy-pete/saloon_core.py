"""Export exactly the human selection, with no optional robot payload."""
from copy import copy
from zipfile import ZipFile
import saloon,installer

def package():
    dest=saloon.OUTPUT.with_name('Saloon-Nine-Core.zip')
    staged=dest.with_suffix('.partial.zip')
    saloon.check(saloon.OUTPUT)
    try:
        with ZipFile(saloon.OUTPUT) as source,ZipFile(staged,'w') as target:
            files=saloon.selection(source,False)
            for name,data in files.items():
                assert not any(t in name.lower() for t in ('easypeasy','prospector.nif','easy-peasy'))
                original=copy(source.getinfo('Saloon/'+name))
                original.filename=name
                target.writestr(original,data,compresslevel=7)
        with ZipFile(staged) as z:
            assert not z.testzip()
            assert len(files)==len(z.namelist()) and all(z.read(k)==v for k,v in files.items())
            assert [p for p in z.namelist() if p.lower().endswith('.esp')]==[saloon.ESP]
        staged.replace(dest)
        print(dest,len(files),installer.digest(dest))
    finally:staged.unlink(missing_ok=True)
if __name__=='__main__':package()
