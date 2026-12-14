"""Run the built cold-start hook under emu2 with controlled firmware replies."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# BH, font height, CRTC port, Compaq ROM, expected color and mono shapes.
CASES = [
    (0xff, 16, 0x3d4, 0, 0x0607, 0x0b0c),
    (0xff, 14, 0x3b4, 0, 0x0607, 0x0b0c),
    (0xff, 16, 0x3d4, 1, 0x0b0c, 0x0b0c),
    (0, 8, 0x3d4, 0, 0x0607, 0x0b0c),
    (0, 14, 0x3d4, 0, 0x0c0d, 0x0b0c),
    (0, 16, 0x3d4, 0, 0x0e0f, 0x0b0c),
    (0, 16, 0x3d4, 1, 0x0e0f, 0x0b0c),
    (0, 32, 0x3d4, 0, 0x1e1f, 0x0b0c),
    (1, 8, 0x3b4, 0, 0x0607, 0x0607),
    (1, 14, 0x3b4, 0, 0x0607, 0x0c0d),
    (1, 16, 0x3b4, 0, 0x0607, 0x0e0f),
    (0, 0, 0x3d4, 0, 0x0607, 0x0b0c),
    (0, 7, 0x3d4, 0, 0x0607, 0x0b0c),
    (0, 33, 0x3d4, 0, 0x0607, 0x0b0c),
    (0, 16, 0x3ba, 0, 0x0607, 0x0b0c),
    (2, 16, 0x3d4, 0, 0x0607, 0x0b0c),
]


def main():
    data = (ROOT / 'ccpm.sys').read_bytes()[0x8ae0:0x8ae0 + 0x7040]
    # The harness has its own segment. Enter via a near CALL and return far
    # using only the unused (in this test) first four bytes of SYSDAT.
    entry = b'\xe8' + (0x687a - 3).to_bytes(2, 'little') + b'\xcb'
    names = ('ADAPTER', 'HEIGHT', 'PORT', 'COMPAQ', 'COLOR', 'MONO')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / 'xios.bin').write_bytes(entry + data[4:])
        for case in CASES:
            defines = ''.join(f'%define {n} {v}\n' for n, v in zip(names, case))
            (folder / 'case.inc').write_text(defines)
            subprocess.run(['nasm', '-f', 'bin', '-o', 'test.com', ROOT / 'tests/cursor.asm'],
                           cwd=folder, check=True, timeout=5)
            result = subprocess.run(['emu2', folder / 'test.com'], cwd=folder, timeout=5)
            if result.returncode:
                raise RuntimeError(f'XIOS probe failed for {case}')
    print(f'PASS: {len(CASES)} XIOS cursor cases')


if __name__ == '__main__':
    main()
