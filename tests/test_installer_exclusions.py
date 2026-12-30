"""Exercise inventory gates without extracting or modifying either archive."""
from unittest import TestCase,main
from zipfile import ZipFile
import installer_independent as check


class BaseInventory(TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(check.DEFAULT) as base:cls.names=base.namelist()
    def test_reference(self):
        check.verify_payload(self.names)
    def test_separate(self):
        for rel in ('FCQAPoolTrace.txt','fcQAFliGhtSeat.txt','saves/probe.fos','saves/save.txt',
                    'Meshes/PrizeCues/3.nif','RoadsideBikes.ini','docs/qa.LOG',
                    'Scripts/FilthyCasualPool/Tour19.txt','meshes/FilthyCasual/QA/a.nif',
                    'items/FC41.dds','RobCo-Filthy-QA-Terminal.md','RoadsideSites.txt',
                    'TableTour/footprint.dds','Extra.ESP','NVSE/Plugins/Extra.DLL',
                    'tools/probe.cmd','RobCoFilthyQA.dll','QA.DMP','captures/view.png'):
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                check.verify_payload(self.names+['Pool/'+rel])
    def test_required(self):
        for member in self.names:
            if member.casefold().endswith(('.dll','.esp')):
                with self.subTest(member=member), self.assertRaises(ValueError):
                    check.verify_payload([p for p in self.names if p!=member])


if __name__=='__main__':main()
