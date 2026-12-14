"""Check the keyboard make hook in isolation, using the assembled kernel bytes."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = bytearray((ROOT / 'ccpm.sys').read_bytes()[0x8ae0:0x8ae0 + 0x3a05])
    # Stop at the original continuations before they call the actual OS.
    # Trap in the temporary copy only. CLC = normal, STC = Scroll Lock.
    data[0x1080:0x1082] = b'\xf8\xc3'
    data[0x1077:0x1079] = b'\xf9\xc3'
    data[0x121f:0x1221] = b'\xf8\xc3'  # after the native event store
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / 'xios.bin').write_bytes(data)
        subprocess.run(['nasm', '-f', 'bin', '-o', 'keys.com', ROOT / 'tests/keys.asm'],
                       cwd=folder, check=True, timeout=5)
        subprocess.run(['emu2', folder / 'keys.com'], cwd=folder, check=True, timeout=15)
    print('PASS: 86016 keyboard cases (84 scans x 256 modifier states x 4 consoles)')


if __name__ == '__main__':
    main()
