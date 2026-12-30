"""Exercise the Windows launcher handoff without opening the game or MO2."""
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import fc_session as gate


def expect_busy():
    try:
        with gate.simulator():
            raise AssertionError('Simulator started while a player was waiting')
    except gate.Busy:
        pass


def main():
    with tempfile.TemporaryDirectory(dir=root/'work') as temp:
        gate.lock_path=Path(temp)/'test.lock'
        helper=[sys.executable,'-B',str(Path(__file__).resolve()),str(gate.lock_path)]
        process=None
        try:
            with gate.simulator():
                process=subprocess.Popen(helper,stdout=subprocess.PIPE,stdin=subprocess.PIPE,text=True)
                assert 'launch next' in process.stdout.readline()
                assert process.poll() is None
            expect_busy()
            assert process.stdout.readline().strip()=='playing'
            expect_busy()
            process.communicate('closed\n',timeout=5)
            assert process.returncode==0
            with gate.simulator():
                pass
        finally:
            if process and process.poll() is None:
                process.kill()
                process.wait()
    print('PASS launch waits, simulator yields, lock released')


if __name__=='__main__':
    if len(sys.argv)==1:
        main()
    else:
        gate.lock_path=Path(sys.argv[1])
        with gate.headset():
            print('playing',flush=True)
            assert sys.stdin.readline().strip()=='closed'
