"""Only new, unambiguous native host confirmations permit a paired QA join."""
import tempfile
import unittest
from pathlib import Path

from package_pair import HostReceipt

GOOD=b"[mp] hosting 'FCOne' on UDP port 48600 (password set, 8 players max, friends)\r\n"


class ReceiptTests(unittest.TestCase):
    def test_block(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/'TTWVR.log'
            p.write_bytes(GOOD)
            check=HostReceipt(root)
            self.assertFalse(check.recent())
            for item in (b"[mp] hosting on UDP port 48600\n",GOOD.replace(b"set",b"not set"),
                         b"[17:11:03.073] INFO  "+GOOD.replace(b"password set",b"no password"),
                         b"[17:11:03.073] INFO    "+GOOD,b"[17:11:03.073] INFO  [hang] "+GOOD,
                         GOOD.replace(b"FCOne",b"FCTwo"),GOOD.replace(b"48600",b"41600"),b"  "+GOOD,
                         b"[hang] "+GOOD,GOOD.replace(b"password set",b"no password"),GOOD[:-2]):
                with p.open('ab') as out:out.write(item)
                self.assertFalse(check.recent())
            p.write_bytes(b"changed data\n"+GOOD+GOOD)
            self.assertFalse(check.recent())

    def test_new_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('TTWVR.log','TTWVR-prev.log'):
                file=root/name
                file.write_bytes(b"past\n")
                check=HostReceipt(root)
                self.assertFalse(check.recent())
                with file.open('ab') as out:
                    out.write(b"[17:11:03.073] INFO  "+GOOD if name=='TTWVR.log' else GOOD)
                self.assertTrue(check.recent())


if __name__=='__main__':
    unittest.main()
