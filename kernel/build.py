"""Reconstruct the October 1984 IBM PC/XT Concurrent DOS 3.2 kernel."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'base/ccpm.sys'
PARTS = ROOT / 'components'
SHA256 = 'd044ec28ac1cd5ee9b481c3feb00a39f8a1d9b61f70122f0e32afeb0fe2414ae'
DATA = 0x8ae0
# The XIOS entry points start at SYSDAT:0C00. End the maintained slice
# immediately after the known boot tables, leaving the rest opaque.
LAYOUT = (
    ('header', 0, 0x80),
    ('core', 0x80, DATA),
    ('sysdat', DATA, DATA + 0xc00),
    ('xios', DATA + 0xc00, DATA + 0x7040),
    ('tail', DATA + 0x7040, 0x1fb00),
)
ORIGINAL = ((0x1073, 0x10a6), (0x121a, 0x121f), (0x1389, 0x1392), (0x149c, 0x149d),
            (0x27df, 0x27ec), (0x32a3, 0x32a9), (0x32cb, 0x32d0),
            (0x39fb, 0x39fe), (0x667e, 0x6684), (0x687a, 0x68a9))
OVERLAY = 0x3f80
LIMIT = 0x4000


def reference():
    data = BASE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('unsupported base/ccpm.sys (expected IBM PC/XT 3.2 reference)')
    return data


def split():
    data = reference()
    PARTS.mkdir(exist_ok=True)
    manifest = []
    for name, start, end in LAYOUT:
        part = data[start:end]
        (PARTS / (name + '.bin')).write_bytes(part)
        manifest.append(dict(component=name, file_start=start, file_end=end,
                             size=len(part), sha256=hashlib.sha256(part).hexdigest()))
    (PARTS / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


def records(name):
    """Read absolute ASM86 code records, rejecting overlaps and truncated files."""
    result = {}
    eof = False
    for line in (ROOT / name).read_bytes().rstrip(b'\x00\x1a\r\n').splitlines():
        if eof or not line.startswith(b':'):
            raise ValueError(f'{name}: unexpected H86 data')
        record = bytes.fromhex(line[1:].decode('ascii'))
        if len(record) < 5 or len(record) != record[0] + 5 or sum(record) & 255:
            raise ValueError(f'{name}: invalid record length or checksum')
        kind = record[3]
        if kind == 0x81:
            start = int.from_bytes(record[1:3], 'big')
            for offset, value in enumerate(record[4:-1], start):
                if offset in result:
                    raise ValueError(f'{name}: overlapping records')
                result[offset] = value
        elif kind == 1 and not record[0]:
            eof = True
        elif kind != 3:
            raise ValueError(f'{name}: unexpected record type {kind:02x}')
    if not eof or not result:
        raise ValueError(f'{name}: incomplete H86')
    return result


def compose():
    data = reference()
    image = bytearray()
    for name, start, end in LAYOUT:
        part = (PARTS / (name + '.bin')).read_bytes()
        if part != data[start:end]:
            raise ValueError(f'{name}: component differs from reference')
        image.extend(part)
    original = records('xiosorg.h86')
    if original.keys() != {i for start, end in ORIGINAL for i in range(start, end)}:
        raise ValueError('original fragment coverage changed')
    for offset, value in original.items():
        image[DATA + offset] = value
    if image != data:
        raise ValueError('original reconstruction differs from reference')
    if any(image[DATA + OVERLAY:DATA + LIMIT]):
        raise ValueError('expected empty console row list at cold start')

    patch = records('xioscur.h86')
    fixed = {0x39fb, 0x39fc} | set(range(0x687a, 0x6882))
    size = len(patch) - len(fixed)
    if not 0 < size <= LIMIT - OVERLAY or patch.keys() != fixed | set(range(OVERLAY, OVERLAY + size)):
        raise ValueError('invalid overlay, cursor default or hook coverage')
    # The resident keyboard code has a separate reserve. Never place it
    # in the startup-only cursor overlay or the adjacent SETUP buffer.
    keys = records('xioskeys.h86')
    hook = set(range(0x1073, 0x1077))
    start, stop = 0xcc0, 0xd70
    if any(data[DATA + start:DATA + stop]) or data[DATA + stop:DATA + 0xd80] != b'Setup Buffer ==>':
        raise ValueError('unexpected XIOS reserve or SETUP marker')
    size = len(keys) - len(hook)
    if not 0 < size <= stop - start or keys.keys() != hook | set(range(start, start + size)):
        raise ValueError('invalid keyboard extension or hook coverage')
    patch.update(keys)
    for offset, value in patch.items():
        image[DATA + offset] = value
    return {'ccpmorg.sys': data, 'ccpm.sys': bytes(image)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('split', 'rebuild', 'check'))
    action = parser.parse_args().action
    if action == 'split':
        split()
        return
    for name, image in compose().items():
        target = ROOT / name
        if action == 'rebuild':
            target.write_bytes(image)
        elif target.read_bytes() != image:
            raise ValueError(f'{name}: output differs from expected reconstruction')
        print(f'{name}: {len(image)} bytes, SHA-256 {hashlib.sha256(image).hexdigest()}')


if __name__ == '__main__':
    main()
