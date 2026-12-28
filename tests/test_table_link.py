"""Check which scripts and forms actually win in all three playtest selections."""
import hashlib
import json
import re
import struct
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'pool-vr')]
import pool_tour as tour
import powered_cues
import shared_rack
from wastes.plugin_records import records


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    with ZipFile(tour.BASE) as z:
        original=tour.payload(z)
    yield 'Terminal',original
    for path in (tour.PATCH,powered_cues.TARGET):
        manifest=json.loads(path.with_suffix('.json').read_bytes())
        if sha(path)!=manifest['archive'] or sha(tour.BASE)!=manifest['base']:raise ValueError('Stale overlay')
        with ZipFile(path) as z:
            yield path.stem,original|{n:z.read(n) for n in z.namelist()}


class LinkedRack(unittest.TestCase):
    def test_sunny_plugin(self):
        for name,files in inventory():
            with self.subTest(package=name):
                data=files[tour.catalog.STAKES]
                items=[(key&0xffffff,flags,data[offset:offset+size])
                       for tag,key,flags,offset,size,_ in records(data,tops=(b'GLOB',)) if tag==b'GLOB']
                self.assertEqual(len(items),len(shared_rack.NAMES))
                for i,(key,flags,body) in enumerate(items,0x803):
                    self.assertEqual((key,flags),(i,0))
                    self.assertIn((shared_rack.NAMES[i-0x803]+'\0').encode(),body)
                    self.assertTrue(body.endswith(b'FNAM\x01\0fFLTV\x04\0'+struct.pack('<f',0)))
    def test_menu_path(self):
        for name,files in inventory():
            with self.subTest(package=name):
                def read(k):
                    raw=files[tour.scripts.UDF+k+'.txt']
                    self.assertLess(len(raw),15872)
                    self.assertNotIn(b'@them',raw)
                    self.assertNotIn(b'@us',raw)
                    return raw.decode('ascii')
                self.assertIn('TableSeat.txt',read('ChooseMode'))
                self.assertIn('SetFunctionValue request',read('TableVisit'))
                for val in (4,16,17):
                    self.assertIn('"*_FC_PoolRequest" '+str(val),read('TableSeat'))
                self.assertIn('Call linkBegin',read('Start'))
                self.assertIn('linkLeave',read('Close'))
                tick=read('Tick')
                self.assertLess(tick.index('linkPoll'),tick.index('FC:PoolFrame'))
                self.assertLess(tick.index('linkStep'),tick.index('let valid := Call'))
                self.assertIn('linkSeat',read('MatchPhysics'))
                for k in ('TableBegin','TableLink','TableStep','TableLeave'):
                    s=read(k)
                    cond=re.findall(r'^\s*if eval ',s,re.M)
                    self.assertEqual(len(cond),len(re.findall(r'^\s*endif\b',s,re.M)),k)
                    symbols=set(re.findall(r'\bFC(?:Link|Prospector)\w+',s))
                    self.assertLessEqual(symbols,set(shared_rack.NAMES))
                self.assertIn('linkCanAct',read('TableStep'))
                self.assertIn('linkAck',read('TableLink'))
                self.assertIn('linkSeen',read('TableLink'))
                self.assertIn('linkPending',read('TableLink'))
                self.assertIn('linkPending',read('TableStep'))
                self.assertNotIn('@lanes',read('TableLink')+read('TableStep'))
                self.assertNotIn('@times',read('TableBegin'))
                self.assertIn('linkUntil',read('TableLink'))
                for op in ('TableRead','TableWrite'):
                    body=read(op)
                    self.assertIn(op+'.txt',read('Start'))
                    self.assertEqual(body.count('eval slot == '),shared_rack.SLOTS)
                    for i in range(shared_rack.SLOTS):
                        for field in shared_rack.COLUMNS:
                            symbol=f'FCLinkPlay{i:02}{field}'
                            self.assertEqual(body.count(symbol),1)
                            self.assertIn(symbol,shared_rack.NAMES)
                for rack in (1,8191):
                    for serial in (1,2,16,17,2047):
                        ticket=rack*2048+serial
                        self.assertEqual(divmod(ticket,2048),(rack,serial))
                        for value in (-ticket,ticket):
                            self.assertEqual(struct.unpack('<f',struct.pack('<f',value))[0],value)
                self.assertIn('FCLinkHostClosed',read('TableLeave'))
                self.assertIn('let FCLinkGuestBeat := beat',read('TableLink'))
                self.assertIn('let FCLinkHostBeat := firstPulse',read('TableLink'))
                self.assertNotIn('Beat +=',read('TableLink'))
                self.assertIn('linkWait',read('TableBegin'))
                self.assertIn('linkWait',read('TableLink'))
                self.assertIn('CallWhile timerFn coolingFn 3',read('TableLeave'))
                for script in ('Start','Init','TableTimer','TableCooling','TableLeave'):
                    self.assertIn('*_FC_PoolLinkRest',read(script))
                self.assertIn('GetSecondsPassed',read('TableTimer'))
                self.assertLess(read('TableStep').index(' < (times[slot])'),read('TableStep').index('let aLP["linkPending"] := 1'))
                self.assertLess(read('TableLink').index('aLP["linkRead"]'),read('TableLink').index('serial >= 2047'))
                self.assertIn('closed == (0 - rack)',read('TableLink'))
                self.assertIn('FCLinkGuestClosed := 0 - rack',read('TableLeave'))
                keys=re.findall(r'SetFunctionValue ([1-9]\d*)',read('TableId'))
                self.assertEqual(len(set(keys)),1 if name=='Terminal' else 40)
                self.assertEqual(len(set(keys)),len(keys))
                self.assertIn('1',keys)


if __name__=='__main__':unittest.main()
