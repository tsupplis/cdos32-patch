"""Boot an exact 320K 3.2 reference floppy copy in a user-supplied PCE XT profile."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FLOPPY = '5b5ff83274024cc4ea755c9dcbd60c98d57d5b883c8c808f55efd0629385ba30'
# Maximum scan line, cursor start and end. Real MDA keeps its native shape.
ADAPTERS = {'cga': (7, 6, 7), 'ega': (13, 12, 13),
            'vga': (15, 14, 15), 'mda': (13, 11, 12)}


def test_disk(path):
    disk = bytearray(path.read_bytes())
    original = (ROOT / 'ccpmorg.sys').read_bytes()
    patched = (ROOT / 'ccpm.sys').read_bytes()
    # Contiguous blocks 1..64, head zero, 4K tracks interleaved by cylinder.
    # The directory occupies the first 2K of cylinder 1. Accept the exact
    # reference or this build already installed, without touching either.
    if len(disk) != 327680:
        raise ValueError('expected a 320K floppy')
    clean = disk.copy()
    installed = bytearray()
    for i, old in enumerate(original):
        track, pos = divmod(0x1800 + i, 4096)
        offset = track * 8192 + pos
        installed.append(disk[offset])
        clean[offset] = old
        disk[offset] = patched[i]
    if installed not in (original, patched) or sha256(clean).hexdigest() != FLOPPY:
        raise ValueError('unsupported 3.2 floppy or kernel')
    return disk


def profile(path):
    text = path.read_text()
    # Keep the XT BIOS, RAM, FDC and display definitions. Exclude host devices
    # and all installed disks. Resolve ROM search paths before changing cwd.
    text = re.sub(r'path\s*=\s*"([^"]+)"',
                  lambda m: f'path = "{(path.parent / m[1]).resolve()}"', text)
    text = re.sub(r'(?m)^\s*(disk|speaker|serial|parport|terminal)\s*\{[^{}]*\}', '', text)
    text = re.sub(r'(boot|memtest)\s*=\s*\d+', r'\1 = 0', text)
    return text + '\nterminal { driver="null" }\n'


def registers(report):
    # PCE prints an indexed CRT array for enhanced cards and named registers
    # for the 6845. Check the actual hardware state independently of SYSDAT.
    crt = re.search(r'CRT=\[([^]]+)\]', report)
    if crt:
        values = bytes.fromhex(crt[1].replace('-', ' '))
        return values[9] & 31, values[10], values[11]
    return tuple(int(re.search(rf'\[{i}\]=([0-9A-F]{{2}})', report)[1], 16)
                 for i in ('09', '10', '11'))


def boot(cfg, disk, video):
    screen = 'b000' if video == 'mda' else 'b800'
    commands = ['c 14000000', f'save "boot" bin {screen}:0000 fa0', 's video',
                'key x', 'c 200000', f'save "typed" bin {screen}:0000 fa0',
                's video', 'save "ram" bin 0:0 a0000', 'q']
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        floppy = folder / 'fd.img'
        floppy.write_bytes(disk)
        # A profile search path may itself contain a different fd.img.
        (folder / 'cfg').write_text(cfg + 'disk { drive=0 type="auto" file="' + str(floppy) + '" }\n')
        result = subprocess.run(['pce-ibmpc', '-c', 'cfg', '-t', 'null', '-g', video],
                                input='\n'.join(commands) + '\n', cwd=folder, timeout=45,
                                capture_output=True, text=True, errors='replace', check=True)
        for name, prompt in [('boot', 'A>'), ('typed', 'A>X')]:
            page = (folder / name).read_bytes()[::2].decode('cp437').upper()
            if 'CONCURRENT FOR THE IBM PC' not in page or prompt not in page:
                raise RuntimeError(f'{video}: missing {prompt} on {name}: {page.strip()}')
        reports = result.stdout.split('-s video')[1:]
        if len(reports) != 2 or any('DEV: ' + video.upper() not in r for r in reports):
            raise RuntimeError(f'{video}: missing PCE video reports')
        expected = ADAPTERS[video]
        for report in reports:
            actual = registers(report)
            if actual != expected:
                raise RuntimeError(f'{video}: expected CRT {expected}, got {actual}')
        ram = (folder / 'ram').read_bytes()
        data = (ROOT / 'ccpm.sys').read_bytes()[0x8ae0:]
        signature = data[0x3299:0x32b4]
        if ram.count(signature) != 1:
            raise RuntimeError(f'{video}: cannot locate unique loaded XIOS')
        base = ram.index(signature) - 0x3299
        for console in range(4):
            addr = base + 0x3a2d + console * 0x40 + 0x2c
            if ram[addr:addr+2] != bytes([expected[2], expected[1]]):
                raise RuntimeError(f'{video}: unexpected shape on console {console}')
        print(f'PASS: {video.upper()} {expected[1]}-{expected[2]}, prompt, echo, four consoles',
              flush=True)


def manager_disk(source, command):
    """Build a throwaway B: with one 3.2 WMENU.CMD in user zero."""
    program = command.read_bytes()
    if sha256(program).hexdigest() != 'cd63514e3ec7803536e54d181c6a77a9b7d8e9ecd8be0e119671f6e3f3c22436':
        raise ValueError('expected the original 13,184-byte CDOS 3.2 WMENU.CMD')
    disk = bytearray(len(source))
    disk[:8192] = source[:8192]
    disk[8192:10240] = bytes([0xe5]) * 2048
    # 103 records in allocation blocks 1..7. The directory uses block 0.
    disk[8192:8224] = (b'\0WMENU   CMD' + bytes([0, 0, 0, 103])
                       + bytes(range(1, 8)) + bytes(9))
    for i, value in enumerate(program):
        track, pos = divmod(0x1800 + i, 4096)
        disk[track * 8192 + pos] = value
    return disk


def keyboard(cfg, disk, manager):
    """Verify foreground console, preserved input and WMENU's native state."""
    header = (ROOT / 'ccpm.sys').read_bytes()[:128]
    segment = int.from_bytes(header[12:14], 'little')
    commands = ['c 14000000']
    checks = []

    def key(name, delay='200000'):
        commands.extend(['key ' + name, 'c ' + delay])

    def expect(console, text, state=0):
        label = f'k{len(checks)}'
        commands.extend([f'save "{label}" bin b800:0 fa0',
                         f'save "{label}.id" bin {segment:x}:39ff 6'])
        checks.append((label, console, text, state))

    def shortcut(name):
        key('+Ctrl +Alt ' + name + ' -Alt -Ctrl', '1000000')

    expect(0, 'A>')
    shortcut('Esc')
    shortcut('0')
    key('0')
    expect(0, 'A>0')
    for number in (2, 3, 4):
        shortcut(str(number))
        key(str(number - 1))
        expect(number - 1, 'A>' + str(number - 1))
    shortcut('1')
    expect(0, 'A>0')
    for console in (1, 2, 3, 0):
        shortcut('Tab')
        expect(console, 'A>' + str(console))
    for number in (2, 3, 4, 1):
        key(f'+Ctrl KP_{number} -Ctrl', '1000000')
        expect(number - 1, 'A>' + str(number - 1))
    if manager:
        key('Backspace')
        for ch in ['b', '+Shift Semicolon -Shift', 'w', 'm', 'e', 'n', 'u']:
            key(ch)
        expect(0, 'A>B:WMENU')
        key('Return', '6000000')
        expect(0, 'WINDOW MANAGER INSTALLED', 1)
        for chord in ('+Ctrl +Alt Esc -Alt -Ctrl', '+Ctrl +Alt 0 -Alt -Ctrl',
                      '+Ctrl KP_Plus -Ctrl'):
            key(chord, '1000000')
            expect(0, 'PLACE SIZE SCROLL TRACKING DISPLAY COLOR WRITE ABORT', 2)
            key('Esc', '1000000')
            expect(0, 'PRINTER=0 WIN', 1)
        shortcut('2')
        expect(1, 'A>1', 1)

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        drives = [disk]
        if manager:
            drives.append(manager_disk(disk, manager))
        for drive, image in enumerate(drives):
            file = folder / f'fd{drive}.img'
            file.write_bytes(image)
            cfg += 'disk { drive=%d type="auto" file="%s" }\n' % (drive, file)
        (folder / 'cfg').write_text(cfg)
        result = subprocess.run(['pce-ibmpc', '-c', 'cfg', '-t', 'null', '-g', 'vga'],
                                input='\n'.join(commands + ['q', '']), cwd=folder, timeout=90,
                                capture_output=True, text=True, errors='replace', check=True)
        if 'unknown key' in (result.stdout + result.stderr).lower():
            raise RuntimeError('PCE rejected a key name')
        for label, console, text, state in checks:
            screen = (folder / label).read_bytes()[::2].decode('cp437').upper()
            status = (folder / (label + '.id')).read_bytes()
            if (status[0], status[5]) != (state, console) or text not in ' '.join(screen.split()):
                raise RuntimeError(f'{label}: expected {console=} {state=} {text!r}, '
                                   f'got {status.hex()} {" ".join(screen.split())[-200:]}')
    print(f'PASS: {len(checks)} keyboard checkpoints, WMENU {"included" if manager else "not supplied"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--disk', required=True, type=Path)
    parser.add_argument('--wmenu', type=Path, help='optional original 3.2 WMENU.CMD')
    args = parser.parse_args()
    cfg = profile(args.config.resolve())
    disk = test_disk(args.disk)
    for adapter in ADAPTERS:
        boot(cfg, disk, adapter)
    keyboard(cfg, disk, args.wmenu)


if __name__ == '__main__':
    main()
