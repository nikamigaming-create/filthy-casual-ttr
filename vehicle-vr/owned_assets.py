"""Read requested entries from a locally owned New Vegas BSA (version 104)."""
from pathlib import Path
import struct
import zlib

def read_asset(game_data, relative):
    relative = relative.replace('\\', '/').lower()
    archives = ('Fallout - Meshes.bsa',) if relative.startswith('meshes/') else ('Fallout - Textures.bsa', 'Fallout - Textures2.bsa')
    for archive in archives:
        with (Path(game_data) / archive).open('rb') as f:
            magic, version, offset, flags, folders, files, _, names_length, _ = struct.unpack('<9I', f.read(36))
            if magic != 0x415342 or version != 104:
                raise ValueError('Expected New Vegas BSA v104: ' + archive)
            f.seek(offset)
            directory = [struct.unpack('<QII', f.read(16)) for _ in range(folders)]
            entries = []
            for _, count, _ in directory:
                length = f.read(1)[0]
                folder = f.read(length).rstrip(b'\0').decode().replace('\\', '/')
                for _ in range(count):
                    _, size, position = struct.unpack('<QII', f.read(16))
                    entries.append((folder, size, position))
            names = f.read(names_length).rstrip(b'\0').split(b'\0')
            if len(names) != len(entries) or len(entries) != files:
                raise ValueError('Invalid BSA entry table')
            for (folder, size, position), name in zip(entries, names):
                if (folder + '/' + name.decode()).lower() != relative:
                    continue
                f.seek(position)
                payload = f.read(size & 0x3fffffff)
                if flags & 0x100:
                    payload = payload[1 + payload[0]:]
                if bool(flags & 4) ^ bool(size & 0x40000000):
                    expected, = struct.unpack('<I', payload[:4])
                    payload = zlib.decompress(payload[4:])
                    if len(payload) != expected:
                        raise ValueError('BSA decompression length mismatch')
                return payload
    raise FileNotFoundError(relative)
