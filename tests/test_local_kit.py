"""Reject wrong payout text and private game inputs before showing a playtest link."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import guest_update as update
from zipfile import ZipFile

from local_playtest_kit import pack, stage_private, verify
from local_start import render
from prize_guide import catalog, offered


class LocalKitTests(TestCase):
    def test_disallow_player_mod_folder(self):
        with TemporaryDirectory() as temp:
            other = Path(temp)
            with self.assertRaises(ValueError):
                stage_private(other, {'FC_QA_PRIVATE_VFS':'1','FC_QA_ROUTE':'all','FC_TOUR_POWERED':'1'})
            self.assertFalse(list(other.iterdir()))

    def test_guest_update_is_bound_to_one_private_kit(self):
        env=dict(FC_QA_PRIVATE_VFS='1',FC_QA_ROUTE='all',FC_QA_LOCAL_KIT='base',FC_QA_CHALLENGE='tag')
        with TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            mod=root/'mods/FC Private Playtest'
            target=mod/update.DLL
            target.parent.mkdir(parents=True)
            target.write_bytes(b'before')
            archive=root/'patch.zip'
            pack(archive,{update.DLL:b'after'})
            stamp=dict(before=update.digest(b'before'),after=update.digest(b'after'),
                       base='base',sha256='tag')
            with patch.multiple(update,STAGED=root,PATCH=archive), \
                 patch.object(update,'read',return_value={}), \
                 patch.object(update,'validate',return_value=stamp):
                for k,v in [('FC_QA_PAIR_131','coop'),('FC_QA_PRIVATE_VFS','0'),
                            ('FC_QA_ROUTE','custom'),('FC_QA_LOCAL_KIT','other'),
                            ('FC_QA_CHALLENGE','old')]:
                    with self.assertRaises(ValueError):
                        update.stage(mod,{**env,k:v})
                with self.assertRaises(ValueError):
                    update.stage(root,env)
                self.assertEqual(target.read_bytes(),b'before')
                update.stage(mod,env)
                self.assertEqual(target.read_bytes(),b'after')
                with self.assertRaises(ValueError):
                    update.stage(mod,env)

    def test_same_bytes_and_no_extra_files(self):
        files = {'NVSE/Plugins/example.dll':b'game','docs/controls.md':b'controls'}
        with TemporaryDirectory() as temp:
            z = Path(temp)/'kit.zip'
            pack(z, files)
            verify(z, files)
            with self.assertRaises(ValueError):
                verify(z, dict(files, **{'docs/controls.md':b'changed'}))
            with ZipFile(z,'a') as f:f.writestr('player.fos',b'not part of the kit')
            with self.assertRaises(ValueError):verify(z,files)

    def test_game_must_be_live_and_match_the_archive(self):
        receipt = dict(native={'module':'test'},order=['test.esp'],game={'hostSha':'1'},
                       members=3,sha256='original',length=10,prerequisites=[])
        session = dict(source='Local ZIP',native=receipt['native'],plugins=receipt['order'],
                       game=receipt['game'],files=3,archive='original',pid=9,frames=[34,50])
        self.assertIn('34',render(receipt,session))
        for k,v in (('frames',[20,20]),('frames',[40,25]),('pid',0),('source','components'),
                    ('archive','old'),('files',2),('native',{}),('plugins',[])):
            with self.assertRaises(ValueError):
                render(receipt,dict(session,**{k:v}))


class OfferTests(TestCase):
    def test_wrong_tier_or_price(self):
        _,people=catalog.read()
        gob=next(a for a in people if a.name=='Gob')
        lines='GOB  /  ROOKIE\nUnder the Bar Cue   +   50 caps\nFirst win only'
        def check(text):
            return offered(gob,dict(opponent='Gob',terms=text))
        self.assertEqual(check(lines),lines)
        for old,new in [('ROOKIE','SHARK'),('50','150'),('GOB','NOVA'),('Bar Cue','Wrong'),
                        ('First win only','Every match')]:
            with self.assertRaises(ValueError):check(lines.replace(old,new))


if __name__=='__main__':
    main()
