"""Negative tests for the 1.3 combined launchers. All files are temporary stand-ins."""
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch
import io
import json
import os
import sys
import tempfile
import unittest


ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
os.environ['FC_TTR_VERSION']='1.3'
import play_everything as launch


class Slots(unittest.TestCase):
    def setUp(self):
        ctx=ExitStack()
        self.addCleanup(ctx.close)
        ctx.enter_context(redirect_stdout(io.StringIO()))
        parent=ROOT/'work/race-regression'
        parent.mkdir(exist_ok=True,parents=True)
        root=Path(ctx.enter_context(tempfile.TemporaryDirectory(dir=parent))).resolve()
        base,road=launch.base,launch.waste
        mods=root/'mods'
        self.base=mods/base.name
        self.road=mods/road.NAME
        self.archery=mods/launch.ARCHERY_MOD_NAME
        self.races=mods/launch.RACES_MOD_NAME
        self.ez=mods/launch.EZPZ_MOD_NAME
        self.overwrite=root/'overwrite'
        self.slot=root/'profiles'/launch.profile_name(True)
        ctx.enter_context(patch.multiple(base,mo=root,mod=self.base,preflight=lambda:None,
                                         manifest=self.base/'managed'))
        ctx.enter_context(patch.object(road,'MOD',self.road))
        combined={mods/d.name:entries for d,entries in launch.COMBINED.items()}
        ctx.enter_context(patch.multiple(launch,ARCHERY_MOD=self.archery,RACES_MOD=self.races,
                                         EZPZ_MOD=self.ez,COMBINED=combined,RELEASE=self.races/'receipt'))
        for folder,entries in combined.items():
            for rel in entries:self.put(folder/rel)
        self.put(launch.RELEASE,launch.record_release(launch.installed_files()))
        self.put(mods/base.ttr_host.HOST/base.ttr_host.PLUGIN)
        self.adapter=Path('NVSE/Plugins/FilthyCasualPool.dll')
        for folder,rel,marker in ((self.base,self.adapter,base.manifest),
                                  (self.road,Path(road.ESP),self.road/road.MARK)):
            self.put(folder/rel)
            self.put(marker,json.dumps({rel.as_posix():base.digest(folder/rel)}).encode())
        for enabled in (False,True):
            dst=root/'profiles'/launch.profile_name(enabled)
            self.put(dst/'settings.ini',b'LocalSaves=true\nLocalSettings=true\n')
            for suffix in ('.fos','.nvse'):self.put(dst/'saves'/('FC_Stocked'+suffix))
            providers=[self.archery,self.ez,self.races]+([self.road] if enabled else [])
            providers+=[self.base,mods/base.ttr_host.HOST]
            self.put(dst/'modlist.txt',''.join('+'+f.name+'\r\n' for f in providers).encode())
            extra=[road.ESP] if enabled else []
            extra+=['FCArchery.esp','FCEasyPeasy.esp','FCSaloonNine.esp',launch.races.ESP]
            for file in ('plugins.txt','loadorder.txt'):
                self.put(dst/file,('\r\n'.join(extra)+'\r\n').encode())
        self.core=root/'profiles'/launch.profile_name(False)
        launch.check_profile(True)
        launch.check_profile(False)

    def put(self,file,data=b'fixture'):
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(data)

    def test_stale_model_or_xml(self):
        for rel in (launch.races.UI,launch.races.MESH/'ScoutHead.nif',Path(launch.races.ESP)):
            file=self.races/rel
            self.put(file,b'old')
            with self.assertRaisesRegex(RuntimeError,'release mismatch'):launch.check_profile(True)
            self.put(file)

    def test_shadowed_files(self):
        for file in (self.overwrite/launch.INPUT,self.archery/self.adapter,self.ez/launch.races.UI):
            self.put(file)
            with self.assertRaisesRegex(RuntimeError,'masks'):launch.check_profile(False)
            file.unlink()

    def test_missing_or_changed_dll(self):
        for file in (self.archery/launch.INPUT,self.ez/launch.PETE,self.base/self.adapter):
            self.put(file,b'old')
            with self.assertRaises(RuntimeError):launch.check_profile(True)
            self.put(file)

    def test_road_disabled_and_duplicate(self):
        for enabled,folder in ((False,self.core),(True,self.slot)):
            for name in ('plugins.txt','loadorder.txt'):
                file=folder/name
                data=file.read_bytes()
                self.put(file,data+b'*fcthelonghaul.ESP\r\n')
                with self.assertRaisesRegex(RuntimeError,'FCTheLongHaul'):launch.check_profile(enabled)
                self.put(file,data)

    def test_incomplete_save_pair(self):
        self.put(self.slot/'saves/FC_The_Waste.fos')
        self.assertFalse(launch.has_pair(self.slot,'FC_The_Waste'))
        self.put(self.slot/'saves/FC_Stocked.nvse',b'')
        with self.assertRaisesRegex(RuntimeError,'starter pair'):launch.check_profile(True)

    def test_core_plugin_order(self):
        for name in ('plugins.txt','loadorder.txt'):
            file=self.core/name
            data=file.read_bytes()
            *first,a,b=data.splitlines()
            self.put(file,b'\n'.join([*first,b,a]))
            with self.assertRaisesRegex(RuntimeError,'Core Plus plugin order'):launch.check_profile(False)
            self.put(file,data)

    def test_recheck_registered_payload(self):
        previous=launch.installed_files()
        dst=self.races/launch.races.UI
        self.put(dst,b'personal menu')
        with self.assertRaisesRegex(RuntimeError,'release changed'):
            launch.prepare_release(previous,{})
        self.assertEqual(dst.read_bytes(),b'personal menu')
        launch.RELEASE.unlink()
        with self.assertRaisesRegex(RuntimeError,'unregistered race file'):
            launch.prepare_release(previous,{})
        self.assertEqual(dst.read_bytes(),b'personal menu')

    def test_host_upgrade(self):
        # The same files recorded on an older checked host are not local edits.
        receipt=launch.json.loads(launch.RELEASE.read_bytes())
        older=next(v[1] for v in launch.base.ttr_host.PATCHES.values() if v[1]!=receipt['ttwvr'])
        self.put(launch.RELEASE,launch.json.dumps({**receipt,'ttwvr':older}).encode())
        launch.prepare_release(launch.installed_files(),{})
        self.put(launch.RELEASE,launch.json.dumps({**receipt,'ttwvr':'0'*64}).encode())
        with self.assertRaisesRegex(RuntimeError,'Unknown TTWVR build'):
            launch.prepare_release(launch.installed_files(),{})

    def test_preserve_stage(self):
        with self.assertRaisesRegex(RuntimeError,'Preserving existing profile'):launch.stage_profile(True)

    def test_concurrent_edit(self):
        dst=self.core/'modlist.txt'
        with self.assertRaisesRegex(RuntimeError,'Changed during preparation'):
            launch.install_files({dst:b'new'},lambda:None,{dst:b'old'})
        def outside():
            self.put(dst,b'personal edit')
            raise RuntimeError('interrupt')
        with self.assertRaisesRegex(RuntimeError,'Preserved edits'):
            launch.install_files({dst:b'new'},outside)
        self.assertEqual(dst.read_bytes(),b'personal edit')

    def test_rollback(self):
        dst=self.core/'modlist.txt'
        new=self.races/'new'
        original=dst.read_bytes()
        def fail():raise RuntimeError('unverified')
        with self.assertRaisesRegex(RuntimeError,'unverified'):
            launch.install_files({dst:b'new',new:b'staged'},fail)
        self.assertEqual(dst.read_bytes(),original)
        self.assertFalse(new.exists())


if __name__=='__main__':unittest.main()
