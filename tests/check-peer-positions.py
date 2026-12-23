"""Keep paired position reads on one guest update and reject stale samples."""
from unittest.mock import Mock, patch
import native_truck


def exercise(drop=None, stale=False, invalid=False):
    events=[]
    class Trace:
        entry=b''
        def read_bytes(self):
            return self.entry

    trace=Trace()

    def publish(text,*,ack_interval=.003):
        assert 0 < ack_interval <= .005
        events.append('guest')
        commands=text.splitlines()
        assert len(commands)==3 and all(command.startswith('expr ') for command in commands)
        for axis,command in zip((1,2,6),commands):
            assert f' {axis} "FF000123"' in command
            if axis==drop:continue
            value='nan' if invalid else str(100*axis)
            trace.entry+=(f'TEST EXPR {command[5:]} => ok=1 type=1 number={value} form=00000000\n').encode()
    if stale:
        publish('\n'.join(f'expr (test {a} "FF000123") + (0 * 0)' for a in (1,2,6)))
        events.clear()
    def observe():
        events.append('host')
        return dict(tick=3)

    with patch.object(native_truck,'path',trace),patch.object(native_truck.time,'sleep'):
        guest=Mock()
        guest.send.side_effect=(lambda text,**kw:None) if stale else publish
        result=native_truck.position(guest,'test','FF000123',0,observe,(1,2,6))
        assert guest.send.call_args.kwargs['ack_interval']<=.005
        assert events==['guest','host']
        assert result==({'tick':3},[100.,200.,600.])


exercise()
for changes in (dict(drop=2),dict(stale=True),dict(invalid=True)):
    try:exercise(**changes)
    except RuntimeError:pass
    else:raise AssertionError(changes)
print('Paired position samples checked')
