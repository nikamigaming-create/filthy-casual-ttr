"""Check the exact standalone Easy Peasy test package in adapter-evidence.txt."""
import hashlib
import io
from zipfile import ZipFile


def packaged(installer):
    raw=installer.OUTPUT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='fa6af639f8d112a535e553bf09a0331a0382a5cd4b4cb9d92c288d7542cd0d3d':
        raise ValueError('Unknown Easy Peasy package. Check a new build against its staging files.')
    archive=ZipFile(io.BytesIO(raw))
    try:
        for name,expected in (
            ('GameCore/'+installer.CORE,'d4b5997d0ce95e9b6bc7bc743016782b149adc9cfc627e1c1c3ad1eb74037943'),
            (installer.KEY+'/'+installer.DLL,'04178ba8a9c701a5c1725219fd187b0653170c1e5692ddd962fc42c06a6e4383')):
            if hashlib.sha256(archive.read(name)).hexdigest()!=expected:
                raise ValueError('Unexpected packaged DLL '+name)
        return archive
    except BaseException:
        archive.close()
        raise
