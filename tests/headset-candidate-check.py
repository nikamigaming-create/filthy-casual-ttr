"""Check an isolated update, its rollback and the launcher without starting MO2."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import headset_candidate as h


def refused(function, reason):
    try:
        function()
    except RuntimeError as error:
        if reason not in str(error):
            raise
    else:
        raise AssertionError('Unexpected acceptance of '+reason)


def main():
    with TemporaryDirectory(dir=h.root/'work') as scratch:
        base=Path(scratch)
        current=base/'mod'
        staged=base/'staged'
        profile=base/'profile'
        slot=Path('NVSE/Plugins/SeatedControls.dll')
        for folder in (current,staged):
            (folder/slot).parent.mkdir(parents=True)
            (folder/slot).write_bytes(folder.name.encode())
            (folder/h.marker).write_text(json.dumps({slot.as_posix():h.digest(folder/slot)}))
        (profile/'saves').mkdir(parents=True)
        protected=[profile/'saves/user.fos',profile/'saves/user.nvse',profile/'SeatedControls.ini',current/'settings.ini']
        for path in protected:path.write_bytes(b'preserved')
        old=(current/h.marker).read_bytes()
        with patch.multiple(h,mod=current,profile=profile,manifest=current/h.marker):
            with patch.object(h,'check',side_effect=RuntimeError('failed check')):
                refused(lambda:h.update_binaries(staged),'failed check')
            assert (current/slot).read_bytes()==b'mod' and (current/h.marker).read_bytes()==old
            (staged/slot).write_bytes(b'new')
            (staged/h.marker).write_text(json.dumps({slot.as_posix():h.digest(staged/slot)}))
            (current/slot).write_bytes(b'local edit')
            refused(lambda:h.update_binaries(staged),'Changed local file')
            assert (current/slot).read_bytes()==b'local edit'
            (current/slot).write_bytes(b'mod')
            with patch.object(h,'check') as check:
                h.update_binaries(staged)
                check.assert_called_once()
            assert (current/slot).read_bytes()==b'new'
            content=json.loads((current/h.marker).read_text())
            for rel in sorted(h.guide_files):
                for folder in (current,staged):
                    (folder/rel).parent.mkdir(parents=True,exist_ok=True)
                (staged/rel).write_bytes(rel.encode())
                content[rel]=h.digest(staged/rel)
            def publish_index():
                (staged/h.marker).write_text(json.dumps(content))
            first=sorted(h.guide_files)[0]
            partial=content.pop(first)
            publish_index()
            refused(lambda:h.update_binaries(staged),'file list')
            content[first]=partial
            publish_index()
            (current/first).write_bytes(b'user file')
            refused(lambda:h.update_binaries(staged),'Preserving existing')
            assert (current/first).read_bytes()==b'user file'
            (current/first).unlink()
            with patch.object(h,'check',side_effect=RuntimeError('missing feature')):
                refused(lambda:h.update_binaries(staged),'missing feature')
            assert not any((current/rel).exists() for rel in h.guide_files)
            assert (current/slot).read_bytes()==b'new'
            publish_index()
            with patch.object(h,'check'):
                h.update_binaries(staged)
            assert all(h.digest(current/rel)==sha for rel,sha in content.items())
            assert all(path.read_bytes()==b'preserved' for path in protected)
    h.preflight()
    h.check()
    with patch.object(h,'idle'), patch.object(h.subprocess,'call',return_value=0) as launch, \
            patch.object(sys,'argv',['headset_candidate.py','--play']), \
            patch.dict(os.environ,{'XR_ENABLE_API_LAYERS':'test','SEATED_TEST_DIR':'old','FC_TEST_CONFIG':'old'}):
        assert h.main()==0
        launch.assert_called_once()
        args,kwargs=launch.call_args
        assert args[0]==[str(h.mo/'ModOrganizer.exe'),'-p',h.name,'Tale of Two Wastelands']
        env=kwargs['env']
        assert env['XR_RUNTIME_JSON']==str(h.runtime) and env['FC_PROFILE_DIR']==str(h.profile)
        assert not {'XR_ENABLE_API_LAYERS','SEATED_TEST_DIR','FC_TEST_CONFIG'} & env.keys()
        assert os.environ['XR_ENABLE_API_LAYERS']=='test'
    print('PASS profile validation, update rollback, preservation and headset launch arguments')


if __name__=='__main__':
    main()
