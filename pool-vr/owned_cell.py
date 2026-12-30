"""The saloon's own CELL record, read from the player's installed game."""
import mmap
from pathlib import Path
import struct

SALOON=0x106185


def owned_cell_record(path, form):
    """Copy only the owned CELL metadata, never its existing child references."""
    with Path(path).open("rb") as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
        offset=0
        while offset+24<=len(data):
            tag,size=struct.unpack_from("<4sI",data,offset)
            if tag==b"GRUP":offset+=24;continue
            if tag==b"CELL" and struct.unpack_from("<I",data,offset+12)[0]==form:
                return bytes(data[offset:offset+24+size])
            offset+=24+size
    raise ValueError("Owned saloon CELL metadata not found")
