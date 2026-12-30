"""Negative controls for the dedicated rematch receipt."""
import unittest
from pair_rematch import validate,waiting


def evidence():
    old=[dict(linkRack=11,linkReady=1,linkSite=257,shots=2,moving=0,finished=0) for _ in range(2)]
    def row(t):return [dict(active=0,rack=11,rest=t,cueGuard=0,request=0,elapsed=37-t) for _ in range(2)]
    return [old,row(34),row(32),row(0),dict(site=257,rack=901,active=[1,1],ack=[1,1],serial=[1,1],
            motions=True,contacts=1,shots=[1,1],states=['a'*64]*2)]


class Rematch(unittest.TestCase):
    def test_accepted(self):validate(*evidence())

    def test_old_host_file(self):
        row=dict(mode=4,linkRack=51,linkSite=257,linkSeat=1,shots=0,linkSerial=0,linkCanAct=0)
        self.assertTrue(waiting(row,257,33))
        for key,value in [('linkRack',33),('linkRack',0),('linkSite',1),('linkSeat',2),
                          ('shots',1),('linkSerial',2),('linkCanAct',1),('finished',1),('moving',1)]:
            self.assertFalse(waiting(row|{key:value},257,33))
        self.assertFalse(waiting({},257,33))
        data=evidence()
        data[-1]['contacts']=2
        with self.assertRaises(RuntimeError):validate(*data)

    def test_no_bypass_or_dangling_match(self):
        for i,k,v in [(0,'moving',1),(1,'cueGuard',1),(2,'rest',35),(2,'request',16),
                      (0,'shots',99),(1,'elapsed',0),(3,'elapsed',.1),(2,'rest',.1),
                      (2,'active',1),(2,'rack',1234),(3,'rest',.1)]:
            with self.subTest(i=i,k=k),self.assertRaises(RuntimeError):
                e=evidence()
                e[i][1][k]=v
                validate(*e)

    def test_incomplete_replacement(self):
        for k,v in dict(rack=11,site=1,ack=[1,0],motions=False,contacts=0,states=['',''],active=[0,1],
                        shots=[1,2],serial=[2,2]).items():
            with self.subTest(k=k),self.assertRaises(RuntimeError):
                e=evidence()
                e[-1][k]=v
                validate(*e)


if __name__=='__main__':unittest.main()
