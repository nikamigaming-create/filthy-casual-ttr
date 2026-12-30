"""Read-only state for the isolated TTR 1.1.7 Wrist-Boy regression."""
import ctypes as c
from ctypes import wintypes as w
import sys
pid=int(sys.argv[1])
k=c.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]
k.OpenProcess.restype=w.HANDLE
k.ReadProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]
k.CloseHandle.argtypes=[w.HANDLE]
base=int(sys.argv[2],16)
handle=k.OpenProcess(0x0410,False,pid)
if not handle:raise c.WinError(c.get_last_error())
def read(offset,fmt):
    item=fmt()
    count=c.c_size_t()
    if not k.ReadProcessMemory(handle,base+offset,c.byref(item),c.sizeof(item),c.byref(count)) or count.value!=c.sizeof(item):
        raise c.WinError(c.get_last_error())
    return item.value
try:
    print(read(0x124aa20,c.c_int),read(0xf7d12c,c.c_int),read(0x124a968,c.c_uint64),read(0x124a99c,c.c_ubyte),read(0x12484a8,c.c_int),read(0x124a13a,c.c_ubyte))
finally:
    k.CloseHandle(handle)
