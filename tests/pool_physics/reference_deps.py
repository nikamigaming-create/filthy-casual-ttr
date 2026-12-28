"""Optional isolated WSL comparison prerequisites. Run inside the fixed
poolvr-ref scratch directory with a current Ubuntu package index.
Nothing is installed system-wide. Discard local/ after the reference run.
"""
from pathlib import Path
from subprocess import check_output,run
import re,hashlib,urllib.request,sys
root=Path.cwd()
if root!=Path(__file__).resolve().parents[2]/'work/release-audit/poolvr-ref':raise ValueError(root)
target=root/'local'
target.mkdir(exist_ok=True)
for name in ('gfortran-13-x86-64-linux-gnu','libgfortran5','libquadmath0','libisl23','libmpc3','python3-numpy','libblas3','liblapack3'):
    item=check_output(['apt-cache','show',name],text=True).strip().split('\n\n')[-1]
    props=dict(re.findall(r'^(\w+): (.+)$',item,re.M))
    url='https://archive.ubuntu.com/ubuntu/'+props['Filename']
    assert props['Filename'].startswith('pool/main/') and int(props['Size'])<12500000
    out=root/(name+'.deb')
    print(name,props['Size'],flush=True)
    if not out.is_file():
        with urllib.request.urlopen(url,timeout=25) as r:
            buf=r.read(12500000)
        assert hashlib.sha256(buf).hexdigest()==props['SHA256']
        out.write_bytes(buf)
    assert hashlib.sha256(out.read_bytes()).hexdigest()==props['SHA256']
    run(['dpkg-deb','-x',out,target],check=True)
    out.unlink()
